"""BL-14 follow-up: output_check_mode log_only logs the codes but never fails the row."""

from __future__ import annotations

import logging
import secrets
from pathlib import Path

import pytest
from pydantic import SecretStr, ValidationError

from tests.fixtures.quality_clips import make_clip
from vidgen.domain.codes import DomainError, FailureCode
from vidgen.domain.timing import TimingPlan, expected_output
from vidgen.infrastructure.fakes import FakeQualityChecker
from vidgen.infrastructure.ffmpeg.quality import OutputQualityChecker
from vidgen.settings import Settings
from vidgen.worker.quality_wiring import build_quality_checker
from vidgen.worker.runner import build_quality_checker as runner_build

GOOD_NAME = "ok-clip-name"
LATE = TimingPlan(1.0, 0.0, 0.5, 0.0, 1.0)  # expects the output to be 0.5 s longer


def make(tmp_path: Path, **overrides: object) -> Settings:
    """Settings with throwaway secrets."""
    values: dict[str, object] = {
        "creator_entity": "Test Creator Org",
        "encryption_key": SecretStr(secrets.token_hex(32)),
        "index_key": SecretStr(secrets.token_hex(32)),
        "session_secret": SecretStr(secrets.token_hex(32)),
        "admin_password_hash": SecretStr("x"),
        "storage_root": tmp_path / "media",
        "ai_mode": "local",
    }
    values.update(overrides)
    return Settings(**values)  # type: ignore[arg-type]


@pytest.fixture(scope="module")
def template(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """A good 3 s template."""
    return make_clip(tmp_path_factory.mktemp("qmode") / "template.mp4")


# ---- the setting -------------------------------------------------------------------------


def test_default_mode_is_enforce(tmp_path: Path) -> None:
    assert make(tmp_path).output_check_mode == "enforce"


@pytest.mark.parametrize("mode", ["enforce", "log_only"])
def test_valid_modes_are_accepted(tmp_path: Path, mode: str) -> None:
    assert make(tmp_path, output_check_mode=mode).output_check_mode == mode


@pytest.mark.parametrize("bad", ["ENFORCE", "Log_Only", "off", "", "log-only"])
def test_other_values_are_rejected_case_sensitively(tmp_path: Path, bad: str) -> None:
    with pytest.raises(ValidationError):
        make(tmp_path, output_check_mode=bad)


def test_mode_is_read_from_the_vidgen_environment_variable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("VIDGEN_OUTPUT_CHECK_MODE", "log_only")
    assert make(tmp_path).output_check_mode == "log_only"


def test_builder_is_importable_from_both_modules() -> None:
    assert runner_build is build_quality_checker


# ---- enforce / fake ----------------------------------------------------------------------


def test_enforce_returns_the_real_checker_that_reports_issues(
    template: Path, tmp_path: Path
) -> None:
    checker = build_quality_checker(make(tmp_path, output_check_mode="enforce"))
    assert isinstance(checker, OutputQualityChecker)
    out = make_clip(tmp_path / "o.mp4")
    expected = expected_output([(1.0, 2.0)], [LATE])
    assert "DURATION_MISMATCH" in checker.check(template, out, expected)


@pytest.mark.parametrize("mode", ["enforce", "log_only"])
def test_fake_ai_mode_gets_the_fake_in_both_modes(tmp_path: Path, mode: str) -> None:
    settings = make(tmp_path, ai_mode="fake", output_check_mode=mode)
    assert isinstance(build_quality_checker(settings), FakeQualityChecker)


# ---- log_only ----------------------------------------------------------------------------


def test_log_only_logs_codes_but_returns_no_issues(
    template: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    checker = build_quality_checker(make(tmp_path, output_check_mode="log_only"))
    out = make_clip(tmp_path / f"{GOOD_NAME}.mp4")  # same length, but a longer one is expected
    expected = expected_output([(1.0, 2.0)], [LATE])

    assert checker.check(template, out, expected) == []

    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    assert any("DURATION_MISMATCH" in str(r.__dict__) for r in warnings)
    assert all(GOOD_NAME not in str(r.__dict__) for r in caplog.records)
    assert str(tmp_path) not in caplog.text


def test_log_only_logs_nothing_at_warning_for_a_good_clip(
    template: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    checker = build_quality_checker(make(tmp_path, output_check_mode="log_only"))
    out = make_clip(tmp_path / "o.mp4")
    assert (
        checker.check(template, out, expected_output([(1.0, 2.0)], [TimingPlan(1, 0, 0, 0, 1)]))
        == []
    )
    assert [r for r in caplog.records if r.levelno >= logging.WARNING] == []


def test_log_only_still_raises_internal_error_for_a_missing_tool(
    template: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A broken tool is an infrastructure problem, not a quality issue."""
    empty_bin = tmp_path / "empty-bin"
    empty_bin.mkdir()
    monkeypatch.setenv("PATH", str(empty_bin))  # no ffprobe, no ffmpeg
    checker = build_quality_checker(make(tmp_path, output_check_mode="log_only"))
    out = tmp_path / "o.mp4"
    out.write_bytes(b"not empty")
    with pytest.raises(DomainError) as exc:
        checker.check(template, out)
    assert exc.value.code == FailureCode.INTERNAL_ERROR


def test_log_only_empty_output_returns_no_issues(template: Path, tmp_path: Path) -> None:
    checker = build_quality_checker(make(tmp_path, output_check_mode="log_only"))
    out = tmp_path / "zero.mp4"
    out.write_bytes(b"")
    assert checker.check(template, out) == []
