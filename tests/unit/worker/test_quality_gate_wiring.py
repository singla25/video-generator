"""C-31: the gate only logs; it never changes what the output check says."""

from __future__ import annotations

import logging
from pathlib import Path
from types import SimpleNamespace

import pytest

from vidgen.domain.quality import OutputExpectation
from vidgen.infrastructure.fakes import FakeQualityChecker
from vidgen.worker import quality_wiring
from vidgen.worker.quality_wiring import LogOnlyQualityGate

EXPECTED = OutputExpectation(0.0, ())


def run(monkeypatch: pytest.MonkeyPatch, result: list[str] | Exception) -> list[str]:
    def fake(*_: object) -> list[str]:
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(quality_wiring, "audio_issues", fake)
    monkeypatch.setattr(quality_wiring, "picture_issues", lambda *_: [])
    gate = LogOnlyQualityGate(FakeQualityChecker(), 0.03, 5.0)
    return gate.check(Path("t"), Path("o"), EXPECTED)


@pytest.mark.parametrize("result", [["AUDIO_CLICK"], [], RuntimeError("boom")])
def test_the_row_is_never_failed_by_the_gate(
    monkeypatch: pytest.MonkeyPatch, result: list[str] | Exception
) -> None:
    assert run(monkeypatch, result) == []


def test_what_it_notices_is_logged(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    with caplog.at_level(logging.INFO):
        run(monkeypatch, ["AUDIO_CLICK"])
    assert [getattr(r, "issues", None) for r in caplog.records] == ["AUDIO_CLICK"]


@pytest.mark.parametrize(
    ("mode", "asked", "built"),
    [("local", True, True), ("local", False, False), ("fake", True, False)],
)
def test_the_name_check_is_opt_in_and_local_only(mode: str, asked: bool, built: bool) -> None:
    settings = SimpleNamespace(
        ai_mode=mode,
        quality_gate_name_check=asked,
        quality_gate_mode="log_only",
        spoken_suffix="जी",
        row_timeout_seconds=5,
    )
    made = quality_wiring.build_name_check(settings, object())  # type: ignore[arg-type]
    assert (made is not None) is built
