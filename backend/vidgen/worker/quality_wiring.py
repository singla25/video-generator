"""Worker builders for the output quality checker and the temp-file cleanup (BL-14)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import timedelta
from pathlib import Path

from vidgen.domain.quality import OutputExpectation
from vidgen.domain.timing import MS_PER_SECOND
from vidgen.infrastructure.fakes import FakeQualityChecker
from vidgen.infrastructure.ffmpeg.gate_audio import audio_issues
from vidgen.infrastructure.ffmpeg.gate_picture import picture_issues
from vidgen.infrastructure.ffmpeg.quality import OutputQualityChecker
from vidgen.infrastructure.local_ai.gate_speech import NameHeardCheck
from vidgen.infrastructure.storage.local import LocalStorage
from vidgen.ports.interfaces import QualityChecker, SpeechToText
from vidgen.settings import Settings

FFMPEG = "ffmpeg"
logger = logging.getLogger(__name__)


class LogOnlyQualityChecker:
    """Runs a real checker but only logs the issue codes; the row is never failed by them.

    Infrastructure errors (tool unavailable) still propagate.
    """

    def __init__(self, inner: QualityChecker) -> None:
        self._inner = inner

    def check(
        self, template: Path, output: Path, expected: OutputExpectation | None = None
    ) -> list[str]:
        """Log the codes found at WARNING (codes only) and return no issues."""
        codes = self._inner.check(template, output, expected)
        if codes:
            logger.warning(
                "output check issues ignored (log_only)", extra={"issues": ",".join(codes)}
            )
        return []


def build_quality_checker(settings: Settings) -> QualityChecker:
    """The real checker for local and modal modes; the fake only in fake mode."""
    if settings.ai_mode == "fake":
        return FakeQualityChecker()
    checker = OutputQualityChecker(
        ffmpeg_path=FFMPEG,
        timeout_seconds=settings.row_timeout_seconds,
        duration_tolerance_ms=settings.duration_tolerance_ms,
        loudness_tolerance_lu=settings.loudness_tolerance_lu,
        loudness_tolerance_short_lu=settings.loudness_tolerance_short_lu,
    )
    return LogOnlyQualityChecker(checker) if settings.output_check_mode == "log_only" else checker


class LogOnlyQualityGate:
    """Adds the audio and picture gate checks after the output check; logged, never returned.

    Nothing the gate does can fail a row: its own errors are logged and ignored.
    """

    def __init__(self, inner: QualityChecker, crossfade_s: float, timeout_seconds: float) -> None:
        self._inner = inner
        self._crossfade_s = crossfade_s
        self._timeout = timeout_seconds

    def check(
        self, template: Path, output: Path, expected: OutputExpectation | None = None
    ) -> list[str]:
        """Return exactly what the wrapped check returns."""
        codes = self._inner.check(template, output, expected)
        if not codes and expected is not None:  # a failing row needs no second opinion
            self._report(template, output, expected)
        return codes

    def _report(self, template: Path, output: Path, expected: OutputExpectation) -> None:
        try:
            noticed = audio_issues(
                FFMPEG, template, output, expected, self._crossfade_s, self._timeout
            )
            noticed += picture_issues(
                FFMPEG, template, output, expected, self._crossfade_s, self._timeout
            )
        except Exception:
            logger.warning("quality gate could not run", exc_info=False)
            return
        logger.log(
            logging.WARNING if noticed else logging.INFO,
            "quality gate result (log_only)",
            extra={"issues": ",".join(noticed)},
        )


def add_quality_gate(settings: Settings, checker: QualityChecker) -> QualityChecker:
    """``checker`` with the log-only gate around it, unless switched off or in fake mode."""
    if settings.ai_mode == "fake" or settings.quality_gate_mode == "off":
        return checker
    crossfade_s = settings.crossfade_ms / MS_PER_SECOND
    return LogOnlyQualityGate(checker, crossfade_s, settings.row_timeout_seconds)


def build_name_check(settings: Settings, stt: SpeechToText) -> NameHeardCheck | None:
    """The log-only name check: only when asked for, and only with real local AI."""
    wanted = settings.quality_gate_name_check and settings.quality_gate_mode == "log_only"
    if not wanted or settings.ai_mode != "local":
        return None
    return NameHeardCheck(stt, FFMPEG, settings.spoken_suffix, settings.row_timeout_seconds)


def build_temp_cleanup_job(settings: Settings) -> Callable[[], int]:
    """A pass that removes stale ``.tmp-*`` files from storage; returns how many it removed."""
    storage = LocalStorage(settings.storage_root)
    max_age = timedelta(seconds=settings.temp_max_age_seconds)

    def job() -> int:
        removed = storage.remove_stale_temp(max_age)
        if removed:
            logger.info("stale temp files removed", extra={"count": removed})
        return removed

    return job
