"""Real FFmpeg output: the pause after a new name keeps the template's room noise."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.fixtures.analysis import decode_pcm, duration_of, rms_dbfs, window
from tests.fixtures.templates import make_label_png, make_template, make_tone_wav
from tests.integration.ffmpeg.conftest import DEFAULT_METADATA
from vidgen.domain.timing import TimingRules, plan_timing
from vidgen.infrastructure.ffmpeg.encoder import FfmpegVideoEncoder

SLOT = (1.0, 2.0)
PAUSE_S = 0.6
GAP_S = 0.25
ROOM_NOISE = 0.004  # peak; about -53 dBFS, as measured in a real template
NAME_S = 0.6  # shorter than the slot, so a long pause follows


@pytest.fixture(scope="module")
def noisy_template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """The usual template with steady noise under everything."""
    folder = tmp_path_factory.mktemp("noisy")
    return make_template(folder / "template.mp4", room_noise=ROOM_NOISE)


def render(work: Path, encoder: FfmpegVideoEncoder, template: Path, name_s: float) -> Path:
    """Render a tone as the new name, with a pause after it."""
    audio = make_tone_wav(work / "new.wav", name_s)
    label = make_label_png(work / "label.png", 320, 24)
    plan = plan_timing(SLOT[1] - SLOT[0], PAUSE_S, name_s, TimingRules(), gap_s=GAP_S)
    out = work / "out.mp4"
    encoder.render(template, audio, SLOT, plan, label, DEFAULT_METADATA, out)
    return out


def test_the_pause_after_the_name_sounds_like_the_template_pause(
    tmp_path: Path, encoder: FfmpegVideoEncoder, noisy_template: Path
) -> None:
    """Positive: every 50 ms of the pause is within 3 dB of the template's own pause."""
    out = render(tmp_path, encoder, noisy_template, NAME_S)
    room = rms_dbfs(window(decode_pcm(noisy_template), 2.1, 2.5))
    sound = decode_pcm(out)
    starts = [1.7 + 0.05 * step for step in range(10)]
    levels = [rms_dbfs(window(sound, start, start + 0.05)) for start in starts]
    assert all(abs(level - room) < 3.0 for level in levels), (room, levels)


def test_the_name_and_the_length_do_not_change(
    tmp_path: Path, encoder: FfmpegVideoEncoder, noisy_template: Path
) -> None:
    """The noise is far below the voice and adds no time."""
    out = render(tmp_path, encoder, noisy_template, NAME_S)
    sound = decode_pcm(out)
    speech = rms_dbfs(window(decode_pcm(noisy_template), 0.2, 0.9))
    assert abs(rms_dbfs(window(sound, 0.2, 0.9)) - speech) < 0.5
    assert abs(duration_of(out) - duration_of(noisy_template) - GAP_S) < 0.1


def test_a_template_with_silent_pauses_keeps_silence(
    tmp_path: Path, encoder: FfmpegVideoEncoder, shared_template: Path
) -> None:
    """Edge: there is no room noise to use, so the pause stays silent as before."""
    out = render(tmp_path, encoder, shared_template, NAME_S)
    assert rms_dbfs(window(decode_pcm(out), 1.7, 2.1)) < -70.0
