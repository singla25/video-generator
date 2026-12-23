"""Real FFmpeg: with a name far longer than its slot, the mouth moves while the name is heard."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tests.fixtures.analysis import (
    FFMPEG,
    decode_pcm,
    duration_of,
    fps_of,
    frame_count,
    rms_dbfs,
    window,
)
from tests.fixtures.templates import make_label_png, make_template, make_tone_wav
from tests.integration.ffmpeg.test_name_gap_output import METADATA, rgb_frames
from vidgen.domain.timing import TimingRules, plan_timing
from vidgen.infrastructure.ffmpeg.encoder import FfmpegVideoEncoder
from vidgen.services.slot_passes import encode_slots, lip_sync_names

SLOT = (1.0, 2.0)
PAUSE_S = 0.6
NAME_S = 2.8  # sped up to 2.38 s: 0.6 s goes into the pause, 0.78 s slows the picture
EXTENSION_S = 0.78


class WhiteMouth:
    """Stands in for the lip sync: a white box for exactly as long as the speech lasts."""

    def sync(
        self,
        video: Path,
        audio: Path,
        out: Path,
        start_s: float = 0.0,
        key_from: Path | None = None,
    ) -> None:
        end = start_s + duration_of(audio)
        box = f"drawbox=x=0:y=100:w=60:h=60:color=white:t=fill:enable='between(t,{start_s},{end})'"
        subprocess.run(  # noqa: S603 - fixed arguments, test fixture
            [FFMPEG, "-v", "error", "-y", "-i", str(video), "-vf", box,
             "-c:v", "libx264", "-crf", "12", "-c:a", "copy", str(out)],
            check=True, timeout=120,
        )  # fmt: skip


def is_white(frame: object) -> bool:
    """True if the middle of the box is white in this frame."""
    pixel = frame.getpixel((30, 130))  # type: ignore[attr-defined]
    return min(pixel) > 225


def test_the_mouth_moves_exactly_while_the_name_is_heard(
    tmp_path: Path, encoder: FfmpegVideoEncoder, shared_template: Path
) -> None:
    speech = make_tone_wav(tmp_path / "speech.wav", NAME_S)
    label = make_label_png(tmp_path / "label.png", 320, 24)
    plan = plan_timing(1.0, PAUSE_S, NAME_S, TimingRules(), gap_s=0.25)
    assert plan.extension_s == pytest.approx(EXTENSION_S)
    made = lip_sync_names(WhiteMouth(), shared_template, speech, [SLOT], tmp_path, [plan], encoder)
    out = tmp_path / "out.mp4"
    encode_slots(encoder, made, speech, label, METADATA, tmp_path, out)
    fps = fps_of(out)
    white = [index / fps for index, frame in enumerate(rgb_frames(out)) if is_white(frame)]
    assert white[0] == pytest.approx(SLOT[0], abs=1.5 / fps)
    # The last picture of the name is held for the gap, so the box ends with the gap.
    assert white[-1] == pytest.approx(SLOT[0] + plan.final_audio_s + plan.gap_s, abs=2.5 / fps)
    assert duration_of(out) == pytest.approx(4.0 + plan.duration_delta_s, abs=0.1)


def test_the_pause_after_the_longest_name_keeps_the_room_noise(
    tmp_path: Path, encoder: FfmpegVideoEncoder
) -> None:
    """The silence added while slowing must not hide the room noise from the search."""
    template = make_template(tmp_path / "noisy.mp4", room_noise=0.004)
    speech = make_tone_wav(tmp_path / "speech.wav", 3.5)
    label = make_label_png(tmp_path / "label.png", 320, 24)
    plan = plan_timing(1.0, PAUSE_S, 3.5, TimingRules(), gap_s=0.25)
    assert plan.extension_s > 1.3
    made = lip_sync_names(WhiteMouth(), template, speech, [SLOT], tmp_path, [plan], encoder)
    out = tmp_path / "out.mp4"
    encode_slots(encoder, made, speech, label, METADATA, tmp_path, out)
    end = SLOT[0] + plan.final_audio_s
    sound = decode_pcm(out)
    room = rms_dbfs(window(decode_pcm(template), 2.1, 2.5))
    levels = [rms_dbfs(window(sound, end + at, end + at + 0.05)) for at in (0.03, 0.08, 0.13)]
    assert all(abs(level - room) < 3.0 for level in levels), (room, levels)


def test_a_slowed_template_is_longer_and_keeps_the_sound_around_the_slot(
    tmp_path: Path, encoder: FfmpegVideoEncoder, shared_template: Path
) -> None:
    out = tmp_path / "slowed.mp4"
    encoder.slow_slot(shared_template, SLOT, EXTENSION_S, out)
    assert abs(frame_count(out) - round((4.0 + EXTENSION_S) * 25)) <= 1
    before, after = decode_pcm(shared_template), decode_pcm(out)
    assert abs(rms_dbfs(window(after, 0.2, 0.9)) - rms_dbfs(window(before, 0.2, 0.9))) < 0.5
    assert rms_dbfs(window(after, 1.1, 1.7)) < -60.0
    tail = 3.0 + EXTENSION_S
    level = rms_dbfs(window(before, 3.0, 3.8))
    assert abs(rms_dbfs(window(after, tail, tail + 0.8)) - level) < 0.5


def test_a_slot_at_the_very_start_can_be_slowed(
    tmp_path: Path, encoder: FfmpegVideoEncoder, shared_template: Path
) -> None:
    """Edge: there is no sound before the slot to add the silence to."""
    out = tmp_path / "slowed.mp4"
    encoder.slow_slot(shared_template, (0.0, 1.0), 0.5, out)
    assert duration_of(out) == pytest.approx(4.5, abs=0.1)
    assert rms_dbfs(window(decode_pcm(out), 0.0, 0.45)) < -60.0
