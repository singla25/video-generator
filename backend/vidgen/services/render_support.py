"""Building blocks of the render pipeline: configuration, outcome, stage timing, helpers."""

from __future__ import annotations

import array
import io
import logging
import math
import struct
import time
import wave
import zlib
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager, nullcontext
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import UUID

from vidgen.domain.codes import DomainError, FailureCode
from vidgen.domain.outcomes import RowOutcomeKind
from vidgen.domain.quality import OutputExpectation
from vidgen.domain.retry import FailureKind, RetryPolicy, classify_exception, failure_code_for
from vidgen.domain.timing import TimingRules
from vidgen.logging import log_event
from vidgen.ports import QualityChecker, Storage, VoiceCloner
from vidgen.ports.progress import StageReporter
from vidgen.ports.rows import (
    ClaimDecision,
    ClaimSnapshot,
    ManifestInput,
    RowJob,
    RowLeases,
)
from vidgen.services.claim_rules import decide_claim
from vidgen.services.manifest import build_manifest_csv, manifest_row

if TYPE_CHECKING:  # speech_cache imports this module
    from vidgen.services.speech_cache import VoicesFirst

logger = logging.getLogger(__name__)

PREVIEW_KEY = "previews/{batch_id}.mp4"
MANIFEST_NAME = "manifest.csv"
WAV_CHUNK_FRAMES = 16384
BAND_ROUNDING_TOLERANCE = 1e-9  # keeps 1300 * 0.10 at 130, not 131
SECONDS_DIGITS = 6  # slot lengths are rounded to microseconds to avoid float noise
STAGE_PUBLISH = "publish"
KIND_BY_DOMAIN_CODE = {
    FailureCode.RENDER_TIMEOUT: FailureKind.TIMEOUT,
    FailureCode.STORAGE_ERROR: FailureKind.STORAGE,
}


LABEL_STYLES = ("none", "bubble", "band")
# Written into every file, with or without a visible label (DD-60).
AI_MARK = {"ai_generated": "true", "comment": "AI-generated: cloned voice and lip sync"}


def _png_chunk(kind: bytes, data: bytes) -> bytes:
    """One PNG chunk: length, type, data and the CRC of type and data."""
    crc = zlib.crc32(kind + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", crc)


def _transparent_png(width: int, height: int) -> bytes:
    """A PNG of ``width`` x ``height`` pixels, all RGBA (0, 0, 0, 0): fully transparent."""
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)  # 8-bit RGBA, no filters
    row = b"\x00" + b"\x00\x00\x00\x00" * width  # filter type 0, then transparent pixels
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", header)
        + _png_chunk(b"IDAT", zlib.compress(row * height))
        + _png_chunk(b"IEND", b"")
    )


# The label of every encode pass except the first: invisible, so only the first pass shows a label
TRANSPARENT_PNG: bytes = _transparent_png(1, 1)


@dataclass(frozen=True)
class RenderConfig:
    """Everything configurable about rendering a row."""

    creator_entity: str
    pause_s: float  # DD-7: the pause after the name; per-template measurement comes later
    timing: TimingRules = field(default_factory=TimingRules)
    retry: RetryPolicy = field(default_factory=RetryPolicy)
    label_band_share: float = 0.10  # share of the frame height covered by the AI label (C2)
    stale_margin_s: float = 60.0  # a PROCESSING row older than timeout + margin is abandoned
    lease_grace_s: float = 30.0  # a new claim has this long to show its lease
    label_style: str = "bubble"  # "bubble", "band" or "none" (DD-32, DD-60)
    name_gap_s: float = 0.0  # DD-34: extra silence and held frame after the new name
    spoken_suffix: str = ""  # DD-39: honorific spoken after the name; "" speaks the name only

    def __post_init__(self) -> None:
        if self.label_style not in LABEL_STYLES:
            raise ValueError(f"unknown label_style {self.label_style!r}; use one of {LABEL_STYLES}")

    @property
    def abandoned_after(self) -> timedelta:
        """How old a PROCESSING row without a lease must be before it is taken over."""
        return timedelta(seconds=self.lease_grace_s)

    @property
    def stale_after(self) -> timedelta:
        """How long a PROCESSING row may run before another worker takes it over."""
        return timedelta(seconds=self.retry.timeout_seconds + self.stale_margin_s)


@dataclass(frozen=True)
class RowOutcome:
    """What a delivery of a row job led to; ``delay_s`` tells when to deliver again."""

    kind: RowOutcomeKind
    code: FailureCode | None = None
    delay_s: float = 0.0


def report_stage(reporter: StageReporter | None, batch_id: UUID, stage: str) -> None:
    """Tell the progress store a preview entered ``stage``; errors never fail the render."""
    if reporter is None:
        return
    try:
        reporter.report(batch_id, stage)
    except Exception as exc:
        logger.warning(
            "preview stage not reported",
            extra={"stage": stage, "batch_id": str(batch_id), "error_type": type(exc).__name__},
        )


def clear_stage(reporter: StageReporter | None, batch_id: UUID) -> None:
    """Remove the progress entry of a finished preview; a failure is logged, not raised."""
    if reporter is None:
        return
    try:
        reporter.clear(batch_id)
    except Exception as exc:
        logger.warning(
            "preview stage not cleared",
            extra={"batch_id": str(batch_id), "error_type": type(exc).__name__},
        )


class Run:
    """One job's context: ids for logging, the stage that is running, and optional progress."""

    def __init__(self, job: RowJob, reporter: StageReporter | None = None) -> None:
        self.job = job
        self.stage_name = ""
        self._reporter = reporter

    @contextmanager
    def stage(self, name: str) -> Iterator[None]:
        """Run a stage and log how long it took (also when it fails)."""
        self.stage_name = name
        report_stage(self._reporter, self.job.batch_id, name)
        started = time.perf_counter()
        try:
            yield
        finally:
            log_event(
                logger,
                "stage finished",
                stage=name,
                duration_ms=round((time.perf_counter() - started) * 1000, 1),
                row_id=self.job.row_id,
                batch_id=self.job.batch_id,
                attempt=self.job.attempts,
            )


def band_height(frame_height: int, share: float) -> int:
    """Height of the label band: ``share`` of the frame height, rounded up."""
    return math.ceil(frame_height * share - BAND_ROUNDING_TOLERANCE)


def classify_failure(exc: BaseException, *, publishing: bool) -> tuple[FailureKind, FailureCode]:
    """Failure kind and stored code for an exception (B8, A4).

    Anything that is not an ``Exception`` here is the queue's time-limit interrupt.
    """
    if not isinstance(exc, Exception):
        return FailureKind.TIMEOUT, failure_code_for(FailureKind.TIMEOUT)
    if isinstance(exc, DomainError):
        return KIND_BY_DOMAIN_CODE.get(exc.code, FailureKind.QUALITY), exc.code
    kind = classify_exception(exc, during_output_write=publishing)
    return kind, failure_code_for(kind)


def is_silent(path: Path) -> bool:
    """True if a 16-bit PCM WAV file holds only zeros. Other files raise (the caller fails)."""
    with wave.open(str(path), "rb") as handle:
        chunks = iter(lambda: handle.readframes(WAV_CHUNK_FRAMES), b"")
        return not any(any(array.array("h", frames)) for frames in chunks)


def write_manifest(storage: Storage, data: ManifestInput) -> None:
    """Write (replace) manifest.csv in the batch folder; a failure never fails the row."""
    key = f"{data.folder_name}/{MANIFEST_NAME}"
    text = build_manifest_csv(manifest_row(r) for r in data.rows)
    try:
        storage.delete(key)
        storage.write(key, io.BytesIO(text.encode("utf-8")))
    except DomainError as exc:
        log_event(logger, "manifest not written", level=logging.ERROR, code=exc.code.value)


def check_output(
    quality: QualityChecker, template: Path, output: Path, expected: OutputExpectation
) -> None:
    """Reject a finished video that the quality checker finds fault with."""
    issues = quality.check(template, output, expected)
    if issues:
        # Only the codes are logged: they never contain names or paths.
        log_event(logger, "output check failed", level=logging.WARNING, code=",".join(issues))
        raise DomainError(FailureCode.OUTPUT_CHECK_FAILED)


def ensure_allowed(job: RowJob) -> None:
    """Consent and a confirmed slot are required before any work (C1, C6)."""
    if not job.template.consent_confirmed:
        raise DomainError(FailureCode.CONSENT_MISSING)
    if not job.template.slot_confirmed or job.template.slot is None:
        raise DomainError(FailureCode.CONTENT_LOCK_VIOLATION)


def voice_for(
    speech: VoicesFirst | None, voice: VoiceCloner, job: RowJob, *, fresh: bool
) -> Callable[[str, Path, Path], float]:
    """The row's voice: prepared or kept audio when there is a store for it (see VoicesFirst)."""
    return voice.synthesize if speech is None else speech.for_row(job, fresh=fresh)


def synthesize(
    voice: Callable[[str, Path, Path], float], text: str, sample: Path, out: Path
) -> float:
    """Create the new speech; an error, zero length or silence is TTS_FAILED (B2)."""
    try:
        seconds = voice(text, sample, out)
        unusable = seconds <= 0 or is_silent(out)
    except Exception as exc:
        raise DomainError(FailureCode.TTS_FAILED) from exc
    if unusable:
        raise DomainError(FailureCode.TTS_FAILED)
    return seconds


def claim_decider(
    config: RenderConfig, leases: RowLeases | None, row_id: UUID, now: datetime
) -> Callable[[ClaimSnapshot], ClaimDecision]:
    """The claim rule for one delivery; a row nobody holds a lease on is taken over sooner."""

    def decide(snapshot: ClaimSnapshot) -> ClaimDecision:
        abandoned = leases is not None and not leases.held(row_id)
        limit = config.abandoned_after if abandoned else None
        return decide_claim(snapshot, now, config.stale_after, abandoned_after=limit)

    return decide


def held(leases: RowLeases | None, row_id: UUID) -> AbstractContextManager[None]:
    """Hold the row's lease for the block; without leases this does nothing."""
    return nullcontext() if leases is None else leases.hold(row_id)
