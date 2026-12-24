"""A name part shorter than one loudness block (0.4 s) is still made as loud as the template."""

from __future__ import annotations

import array
import math
import subprocess
from pathlib import Path

import pytest

from tests.fixtures.analysis import FFMPEG, FFPROBE
from tests.fixtures.templates import make_label_png, make_template, make_tone_wav
from tests.integration.ffmpeg.test_name_gap_output import METADATA
from vidgen.domain.timing import TimingRules, plan_timing
from vidgen.infrastructure.ffmpeg.encoder import FfmpegVideoEncoder

SLOT = (1.0, 1.32)  # as short as a two-syllable name said without a break
NAME_AMPLITUDE = 0.03  # the new recording is far quieter than the template's 440/880 Hz speech
RATE = 16000
INSIDE = (1.08, 1.24)  # clear of both crossfades


def rms(path: Path, start_s: float, end_s: float) -> float:
    """Root mean square of the sound between two times."""
    cmd = [FFMPEG, "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"]
    raw = subprocess.run(cmd, check=True, capture_output=True, timeout=60).stdout  # noqa: S603
    part = array.array("h", raw)[round(start_s * RATE) : round(end_s * RATE)]
    return math.sqrt(sum(value * value for value in part) / len(part))


@pytest.mark.parametrize("name_s", [0.2, 0.32])
def test_a_very_short_name_part_is_as_loud_as_the_template(tmp_path: Path, name_s: float) -> None:
    template = make_template(tmp_path / "template.mp4")
    speech = make_tone_wav(tmp_path / "new.wav", name_s, amplitude=NAME_AMPLITUDE)
    plan = plan_timing(round(SLOT[1] - SLOT[0], 3), 0.0, name_s, TimingRules())
    out = tmp_path / "out.mp4"

    FfmpegVideoEncoder(FFMPEG, ffprobe_path=FFPROBE).render(
        template,
        speech,
        SLOT,
        plan,
        make_label_png(tmp_path / "label.png", 320, 24),
        METADATA,
        out,
    )

    end = min(INSIDE[1], SLOT[0] + name_s - 0.04)
    ratio_db = 20 * math.log10(rms(out, INSIDE[0], end) / rms(template, *INSIDE))
    assert abs(ratio_db) < 3.0, f"the name is {ratio_db:.1f} dB from the template"
