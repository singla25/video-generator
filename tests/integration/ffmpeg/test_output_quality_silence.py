"""BL-14 follow-up: silence is only a problem when the template is audible."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from tests.fixtures.quality_clips import make_clip
from vidgen.domain.timing import TimingPlan, expected_output
from vidgen.infrastructure.ffmpeg.quality import OutputQualityChecker
from vidgen.ports.models import OutputExpectation

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
NO_REGIONS = OutputExpectation(delta_s=0.0, regions=())


@pytest.fixture
def checker() -> OutputQualityChecker:
    """Checker with the real binaries."""
    return OutputQualityChecker(ffmpeg_path=FFMPEG, timeout_seconds=120.0)


@pytest.fixture
def with_regions() -> OutputExpectation:
    """One slot at 1-2 s, no change in length."""
    return expected_output([(1.0, 2.0)], [TimingPlan(1.0, 0.0, 0.0, 0.0, 1.0)])


@pytest.mark.parametrize("expected", [None, NO_REGIONS], ids=["no-expectation", "empty-regions"])
def test_silent_template_and_silent_output_is_not_audio_silent(
    checker: OutputQualityChecker, tmp_path: Path, expected: OutputExpectation | None
) -> None:
    template = make_clip(tmp_path / "t.mp4", audio="silent")
    out = make_clip(tmp_path / "o.mp4", audio="silent")
    assert "AUDIO_SILENT" not in checker.check(template, out, expected)
    assert checker.check(template, out, expected) == []


@pytest.mark.parametrize("expected", [None, NO_REGIONS], ids=["no-expectation", "empty-regions"])
def test_audible_template_and_silent_output_is_audio_silent(
    checker: OutputQualityChecker, tmp_path: Path, expected: OutputExpectation | None
) -> None:
    template = make_clip(tmp_path / "t.mp4")
    out = make_clip(tmp_path / "o.mp4", audio="silent")
    assert "AUDIO_SILENT" in checker.check(template, out, expected)


def test_audible_template_and_silent_output_with_regions_is_audio_silent(
    checker: OutputQualityChecker, tmp_path: Path, with_regions: OutputExpectation
) -> None:
    template = make_clip(tmp_path / "t.mp4")
    out = make_clip(tmp_path / "o.mp4", audio="silent")
    assert "AUDIO_SILENT" in checker.check(template, out, with_regions)


@pytest.mark.parametrize("expected", [None, NO_REGIONS], ids=["no-expectation", "empty-regions"])
def test_no_audio_in_template_and_none_in_output_is_no_issue(
    checker: OutputQualityChecker, tmp_path: Path, expected: OutputExpectation | None
) -> None:
    """Regression: a video without any sound passes."""
    template = make_clip(tmp_path / "t.mp4", audio=None)
    out = make_clip(tmp_path / "o.mp4", audio=None)
    assert checker.check(template, out, expected) == []
