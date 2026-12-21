"""BL-14 follow-up: a missing or unrunnable tool is INTERNAL_ERROR, never a bad video."""

from __future__ import annotations

import logging
import os
import shutil
from pathlib import Path

import pytest

from tests.fixtures.quality_clips import make_clip
from vidgen.domain.codes import DomainError, FailureCode
from vidgen.domain.timing import TimingPlan, expected_output
from vidgen.infrastructure.ffmpeg.quality import OutputQualityChecker

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
SECRET_DIR = "no-such-dir-xyz"  # noqa: S105 - a directory name, not a password
SLOT = (1.0, 2.0)


@pytest.fixture(scope="module")
def template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A good 3 s template with a tone."""
    return make_clip(tmp_path_factory.mktemp("qtool") / "template.mp4")


def assert_internal_error_without_leaks(
    exc: pytest.ExceptionInfo[DomainError], caplog: pytest.LogCaptureFixture, *names: str
) -> None:
    """The error is INTERNAL_ERROR; neither it nor the logs mention paths or file names."""
    assert exc.value.code == FailureCode.INTERNAL_ERROR
    texts = [str(exc.value), repr(exc.value), caplog.text]
    texts += [str(record.__dict__) for record in caplog.records]
    for name in (SECRET_DIR, *names):
        assert all(name not in text for text in texts)


def test_missing_ffprobe_raises_internal_error_without_leaking_the_path(
    template: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    tool = str(tmp_path / SECRET_DIR / "ffprobe-special")
    broken = OutputQualityChecker(ffmpeg_path=FFMPEG, ffprobe_path=tool)
    out = make_clip(tmp_path / "ok-clip-name.mp4")
    with pytest.raises(DomainError) as exc:
        broken.check(template, out)
    assert_internal_error_without_leaks(exc, caplog, "ffprobe-special", "ok-clip-name")


@pytest.mark.skipif(os.geteuid() == 0, reason="root can run a non-executable file")
def test_non_executable_ffprobe_raises_internal_error(
    template: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    fake_tool = tmp_path / "ffprobe-noexec"
    fake_tool.write_text("#!/bin/sh\nexit 0\n")
    fake_tool.chmod(0o644)
    broken = OutputQualityChecker(ffmpeg_path=FFMPEG, ffprobe_path=str(fake_tool))
    out = make_clip(tmp_path / "ok.mp4")
    with pytest.raises(DomainError) as exc:
        broken.check(template, out)
    assert_internal_error_without_leaks(exc, caplog, "ffprobe-noexec")


def test_missing_ffmpeg_raises_internal_error_when_loudness_is_measured(
    template: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    broken = OutputQualityChecker(
        ffmpeg_path=str(tmp_path / SECRET_DIR / "ffmpeg-special"),
        ffprobe_path=shutil.which("ffprobe") or "ffprobe",
    )
    out = make_clip(tmp_path / "ok.mp4")
    expected = expected_output([SLOT], [TimingPlan(1.0, 0.0, 0.0, 0.0, 1.0)])
    assert expected.regions
    with pytest.raises(DomainError) as exc:
        broken.check(template, out, expected)
    assert_internal_error_without_leaks(exc, caplog, "ffmpeg-special")


def test_corrupt_media_with_a_working_ffprobe_is_still_unreadable(
    template: Path, tmp_path: Path
) -> None:
    checker = OutputQualityChecker(ffmpeg_path=FFMPEG, timeout_seconds=120.0)
    out = tmp_path / "garbage.mp4"
    out.write_bytes(bytes(range(256)) * 40)
    assert checker.check(template, out) == ["UNREADABLE_OUTPUT"]


def test_zero_byte_and_missing_output_still_return_codes_when_a_tool_is_missing(
    template: Path, tmp_path: Path
) -> None:
    """These are decided before any tool runs, so a broken tool does not change them."""
    broken = OutputQualityChecker(ffmpeg_path=str(tmp_path / "nope"))
    empty = tmp_path / "zero.mp4"
    empty.write_bytes(b"")
    assert broken.check(template, empty) == ["EMPTY_OUTPUT"]
    assert broken.check(template, tmp_path / "missing.mp4") == ["UNREADABLE_OUTPUT"]
