"""A long name in a short slot must not make a good video fail the output check.

Found in a real run on the Mac (2026-12-23): on a 24 fps template a long spoken name made the
picture 82-155 ms longer than planned, and very short names were rejected for their loudness.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from tests.fixtures.analysis import FFMPEG, duration_of, frame_count
from tests.fixtures.templates import make_label_png, make_template, make_tone_wav
from vidgen.domain.timing import TimingRules, expected_output, plan_timing
from vidgen.infrastructure.ffmpeg.encoder import FfmpegVideoEncoder
from vidgen.infrastructure.ffmpeg.quality import OutputQualityChecker

PAUSE_S = 0.15
GAP_S = 0.25
METADATA = {"creator_entity": "Test Org", "generated_on": "2026-12-23", "batch_id": "batch-1"}


def render_and_check(
    work: Path,
    encoder: FfmpegVideoEncoder,
    template: Path,
    new_audio: Path,
    slot: tuple[float, float],
    new_audio_s: float,
) -> tuple[Path, float, list[str]]:
    """Render one video; return it with the planned length change and the check's issue codes."""
    plan = plan_timing(slot[1] - slot[0], PAUSE_S, new_audio_s, TimingRules(), gap_s=GAP_S)
    label = make_label_png(work / "label.png", 320, 24)
    out = work / "out.mp4"
    encoder.render(template, new_audio, slot, plan, label, METADATA, out)
    expected = expected_output([slot], [plan])
    return out, expected.delta_s, OutputQualityChecker(FFMPEG).check(template, out, expected)


@pytest.mark.parametrize("new_audio_s", [1.0, 1.6, 2.2])
@pytest.mark.parametrize("slot", [(1.0, 1.4), (1.23, 1.91)])
def test_a_slowed_slot_gives_exactly_the_planned_length(
    tmp_path: Path, encoder: FfmpegVideoEncoder, slot: tuple[float, float], new_audio_s: float
) -> None:
    """Positive: template + planned change, within 50 ms and one frame."""
    template = make_template(tmp_path / "t.mp4", fps=24)
    new_audio = make_tone_wav(tmp_path / "new.wav", new_audio_s)

    out, delta_s, issues = render_and_check(
        tmp_path, encoder, template, new_audio, slot, new_audio_s
    )

    assert abs(duration_of(out) - duration_of(template) - delta_s) <= 0.05
    assert abs(frame_count(out) - frame_count(template) - delta_s * 24) <= 1
    assert "DURATION_MISMATCH" not in issues


@pytest.mark.parametrize("burst_s", [0.25, 0.35])
def test_a_very_short_name_is_matched_in_loudness(
    tmp_path: Path, encoder: FfmpegVideoEncoder, burst_s: float
) -> None:
    """Edge: speech under the 400 ms measuring block still gets the template's loudness."""
    template = make_template(tmp_path / "t.mp4")
    new_audio = tmp_path / "short.wav"
    expr = f"aevalsrc='0.05*sin(2*PI*330*t)':s=24000:d={burst_s}"
    subprocess.run(  # noqa: S603
        [FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i", expr, str(new_audio)],
        check=True, capture_output=True, timeout=60,
    )  # fmt: skip

    _, _, issues = render_and_check(tmp_path, encoder, template, new_audio, (1.0, 1.6), burst_s)

    assert issues == []


def test_a_slot_too_short_to_measure_is_matched_over_the_stretch_the_check_reads(
    tmp_path: Path, encoder: FfmpegVideoEncoder
) -> None:
    """Found on the Mac: a 0.32 s name slot has no loudness of its own, so no gain was applied.

    The check reads the slot plus the pause the new name takes over, so the gain must too.
    """
    template = tmp_path / "t.mp4"
    # quiet 440 Hz, then from 1.32 s (right after the 0.32 s slot) a louder word
    audio = "aevalsrc='if(between(t,1.32,2.2),0.4,0.1)*sin(2*PI*440*t)':s=16000:d=4"
    subprocess.run(  # noqa: S603
        [FFMPEG, "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=320x240:r=25:d=4",
         "-f", "lavfi", "-i", audio, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
         str(template)],
        check=True, capture_output=True, timeout=120,
    )  # fmt: skip
    new_audio = make_tone_wav(tmp_path / "new.wav", 1.0, amplitude=0.02)

    _, _, issues = render_and_check(tmp_path, encoder, template, new_audio, (1.0, 1.32), 1.0)

    assert issues == []
