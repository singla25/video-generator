"""A name longer than its slot slows the picture; in-between frames keep it from stuttering."""

from __future__ import annotations

from pathlib import Path

from tests.fixtures.analysis import FFMPEG, FFPROBE, fps_of, frame_count
from tests.fixtures.templates import make_label_png, make_template, make_tone_wav
from tests.integration.ffmpeg.test_name_gap_output import (
    METADATA,
    pixel_difference,
    rgb_frames,
)
from vidgen.domain.timing import TimingRules, expected_frame_count, plan_timing
from vidgen.infrastructure.ffmpeg.encoder import FfmpegVideoEncoder

SLOT = (1.0, 2.0)
PAUSE_S = 0.2
NAME_S = 2.4  # sped up to 2.04 s, 0.2 s goes into the pause, 0.84 s slows the picture
REPEAT_MAX_DIFF = 0.5  # codec noise between two clones of one frame


def test_the_slowed_part_keeps_moving(tmp_path: Path) -> None:
    template = make_template(tmp_path / "template.mp4")
    speech = make_tone_wav(tmp_path / "new.wav", NAME_S, amplitude=0.3)
    label = make_label_png(tmp_path / "label.png", 320, 24)
    plan = plan_timing(1.0, PAUSE_S, NAME_S, TimingRules())
    assert plan.extension_s > 0.5
    out = tmp_path / "out.mp4"
    FfmpegVideoEncoder(FFMPEG, ffprobe_path=FFPROBE).render(
        template, speech, SLOT, plan, label, METADATA, out
    )
    fps = fps_of(out)
    frames = rgb_frames(out)
    first, last = round(SLOT[0] * fps), round((SLOT[1] + plan.extension_s) * fps) - 3
    repeats = sum(
        pixel_difference(frames[i], frames[i + 1]) < REPEAT_MAX_DIFF for i in range(first, last)
    )
    assert repeats == 0, f"{repeats} repeated frames in the slowed part"
    total = expected_frame_count(4.0 + plan.extension_s, fps)
    assert abs(frame_count(out) - total) <= 1
