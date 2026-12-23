"""The per-row render pipeline (AC8-AC12, AC17, AC18, C1-C3, D16, DD-6).

Stages: tts -> lipsync -> encode -> check -> publish. Rows are claimed with a row lock, so two
workers never render one row twice. Failures are classified (B8): crashes, timeouts and
storage errors get one automatic retry, everything else is final. Personal data lives only in
local variables of one job; logs carry ids, codes and timings (C5).
"""

from __future__ import annotations

import logging
import shutil
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from vidgen.domain.codes import DomainError, FailureCode
from vidgen.domain.naming import output_file_name
from vidgen.domain.outcomes import RowOutcomeKind
from vidgen.domain.quality import OutputExpectation
from vidgen.domain.slot_match import Slot
from vidgen.domain.timing import TimingPlan, expected_output, plan_timing
from vidgen.domain.validation import effective_spoken_name
from vidgen.logging import log_event
from vidgen.ports import (
    Clock,
    LabelRenderer,
    LipSyncer,
    QualityChecker,
    Storage,
    VideoEncoder,
    VoiceCloner,
)
from vidgen.ports.progress import StageReporter
from vidgen.ports.rows import (
    ClaimDecision,
    ClaimSnapshot,
    PreviewSink,
    RowGoneError,
    RowJob,
    RowStore,
    RowUpdate,
)
from vidgen.services.claim_rules import decide_claim, decide_completion
from vidgen.services.provider_guard import ProviderGuard
from vidgen.services.render_support import (
    AI_MARK,
    PREVIEW_KEY,
    SECONDS_DIGITS,
    STAGE_PUBLISH,
    RenderConfig,
    RowOutcome,
    Run,
    band_height,
    classify_failure,
    clear_stage,
    is_silent,
    logger,
    write_manifest,
)
from vidgen.services.slot_passes import encode_slots, lip_sync_slots, lipsync_for
from vidgen.services.spoken_text import spoken_text
from vidgen.services.storage_cleanup import delete_stored

__all__ = ["RenderConfig", "RowOutcome", "RowOutcomeKind", "RowRenderer"]


class RowRenderer:
    """Renders rows and previews; one instance serves many jobs and threads."""

    def __init__(
        self,
        *,
        row_store_factory: Callable[[], RowStore],
        storage: Storage,
        voice: VoiceCloner,
        lipsync: LipSyncer,
        lipsync_high: LipSyncer | None = None,
        encoder: VideoEncoder,
        quality: QualityChecker,
        name_check: Callable[[Path, OutputExpectation, str], None] | None = None,
        labels: LabelRenderer,
        clock: Clock,
        config: RenderConfig,
        preview_sink: PreviewSink,
        stage_reporter: StageReporter | None = None,
        provider_guard: ProviderGuard | None = None,
    ) -> None:
        self._store = row_store_factory()
        self._storage = storage
        self._voice = voice
        self._lipsync = lipsync
        self._lipsync_high = lipsync_high
        self._encoder = encoder
        self._quality = quality
        self._name_check = name_check
        self._labels = labels
        self._clock = clock
        self._config = config
        self._preview_sink = preview_sink
        self._stage_reporter = stage_reporter
        self._guard = provider_guard

    # ---- rows --------------------------------------------------------------------------

    def render(self, batch_id: UUID, row_id: UUID) -> RowOutcome:
        """Handle one delivery of a row job."""
        config, started = self._config, self._clock.now()

        def decide(snapshot: ClaimSnapshot) -> ClaimDecision:
            return decide_claim(snapshot, started, config.stale_after)

        if self._guard is None:  # today's behaviour: the store is called exactly as before
            claim = self._store.claim(batch_id, row_id, decide, started)
        else:
            claim = self._store.claim(batch_id, row_id, decide, started, gate=self._guard)
        if claim.job is None:
            return RowOutcome(claim.outcome)
        run = Run(claim.job)
        try:
            key = self._produce_output(run)
        except Exception as exc:
            kind, code = classify_failure(exc, publishing=run.stage_name == STAGE_PUBLISH)
            log_event(
                logger,
                "row failed",
                level=logging.WARNING,
                code=code.value,
                row_id=run.job.row_id,
                batch_id=batch_id,
                attempt=run.job.attempts,
            )
            retry = config.retry.should_retry(kind, run.job.attempts)
            update = RowUpdate("QUEUED") if retry else self._failed(code, started, run.job)
            outcome = (
                RowOutcome(RowOutcomeKind.RETRY, code, config.retry.delay_seconds)
                if retry
                else RowOutcome(RowOutcomeKind.FAILED, code)
            )
        else:
            seconds = self._elapsed(started)
            update = RowUpdate(
                "COMPLETED",
                output_key=key,
                render_seconds=seconds,
                cost_usd=self._cost(run.job, seconds),
            )
            outcome = RowOutcome(RowOutcomeKind.COMPLETED)
        try:
            manifest = self._store.finish(
                batch_id, row_id, update, self._clock.now(), decide_completion
            )
        except RowGoneError:  # nothing points at the video, so nothing else would remove it
            delete_stored(self._storage, [update.output_key] if update.output_key else [])
            return RowOutcome(RowOutcomeKind.NOOP)
        if manifest is not None:
            write_manifest(self._storage, manifest)
        return outcome

    def _failed(self, code: FailureCode, started: datetime, job: RowJob) -> RowUpdate:
        seconds = self._elapsed(started)
        return RowUpdate(
            "FAILED",
            failure_code=code.value,
            render_seconds=seconds,
            cost_usd=self._cost(job, seconds),
        )

    def _cost(self, job: RowJob, seconds: float) -> float | None:
        """Measured cost of the row; None when no provider guard is wired (legacy)."""
        return None if self._guard is None else self._guard.cost_usd(job.provider_id, seconds)

    def _elapsed(self, started: datetime) -> float:
        return (self._clock.now() - started).total_seconds()

    def _produce_output(self, run: Run) -> str:
        """Render a claimed row and store its output; returns the storage key."""
        job = run.job
        if job.attempts > self._config.retry.total_attempts:
            raise DomainError(FailureCode.INTERNAL_ERROR)  # a worker died on every attempt
        self._ensure_allowed(job)
        key = f"{job.folder_name}/{output_file_name(job.voter_id)}"
        if self._storage.exists(key):
            return key  # the worker died after storing the file but before saving the status
        with self._video(run) as video, run.stage(STAGE_PUBLISH), video.open("rb") as handle:
            return self._storage.write(key, handle)

    # ---- previews ----------------------------------------------------------------------

    def render_preview(self, batch_id: UUID, row_id: UUID, attempt: int = 1) -> RowOutcome:
        """Render the preview of a row into the preview location and report the result."""
        job = self._store.preview_job(batch_id, row_id)
        if job is None:
            return RowOutcome(RowOutcomeKind.NOOP)
        run = Run(job, self._stage_reporter)
        try:
            self._ensure_allowed(job)
            key = PREVIEW_KEY.format(batch_id=batch_id)
            with self._video(run) as video, run.stage(STAGE_PUBLISH), video.open("rb") as handle:
                self._storage.delete(key)  # a new preview replaces the old one
                stored = self._storage.write(key, handle)
        except Exception as exc:
            kind, code = classify_failure(exc, publishing=run.stage_name == STAGE_PUBLISH)
            if self._config.retry.should_retry(kind, attempt):
                return RowOutcome(RowOutcomeKind.RETRY, code, self._config.retry.delay_seconds)
            self._preview_sink.preview_failed(batch_id, code)
            clear_stage(self._stage_reporter, batch_id)
            return RowOutcome(RowOutcomeKind.FAILED, code)
        self._preview_sink.preview_rendered(batch_id, stored)
        clear_stage(self._stage_reporter, batch_id)
        return RowOutcome(RowOutcomeKind.COMPLETED)

    # ---- pipeline ----------------------------------------------------------------------

    @staticmethod
    def _ensure_allowed(job: RowJob) -> None:
        """Consent and a confirmed slot are required before any work (C1, C6)."""
        if not job.template.consent_confirmed:
            raise DomainError(FailureCode.CONSENT_MISSING)
        if not job.template.slot_confirmed or job.template.slot is None:
            raise DomainError(FailureCode.CONTENT_LOCK_VIOLATION)

    @contextmanager
    def _video(self, run: Run) -> Iterator[Path]:
        """Produce the finished video in a temporary folder that is always removed."""
        with TemporaryDirectory(prefix="vidgen-row-") as folder:
            yield self._produce_video(run, Path(folder))

    def _produce_video(self, run: Run, folder: Path) -> Path:
        """tts -> lipsync -> encode -> check. Returns the path of the checked output."""
        job = run.job
        slots = job.template.slots  # sorted by start; the primary slot is one of them
        assert slots  # noqa: S101 - guaranteed by _ensure_allowed
        template = folder / "template.mp4"
        with (
            run.stage("fetch"),
            self._storage.open(job.template.video_key) as source,
            template.open("wb") as target,
        ):
            shutil.copyfileobj(source, target)  # streamed: a template can be up to 500 MB
        speech = folder / "speech.wav"
        with run.stage("tts"):
            spoken = spoken_text(
                effective_spoken_name(job.name, job.spoken_name), self._config.spoken_suffix
            )
            seconds = self._synthesize(spoken, template, speech)
        plans = [self._slot_plan(slot, seconds) for slot in slots]
        with run.stage("lipsync"):
            lipsync = lipsync_for(job.lipsync_quality, self._lipsync, self._lipsync_high)
            synced = lip_sync_slots(lipsync, template, speech, slots, folder)
        label = folder / "label.png"
        height = job.template.height
        if self._config.label_style == "band":
            height = band_height(height, self._config.label_band_share)
        self._labels.render_label(job.template.width, height, label)
        output = folder / "output.mp4"
        metadata = {
            "creator_entity": self._config.creator_entity,
            "generated_on": self._clock.now().date().isoformat(),
            "batch_id": str(job.batch_id),
            **AI_MARK,
        }
        with run.stage("encode"):
            encode_slots(
                self._encoder, synced, speech, slots, plans, label, metadata, folder, output
            )
        with run.stage("check"):
            expected = expected_output(slots, plans)
            issues = self._quality.check(template, output, expected)
            if issues:
                # Only the codes are logged: they never contain names or paths.
                log_event(
                    logger, "output check failed", level=logging.WARNING, code=",".join(issues)
                )
                raise DomainError(FailureCode.OUTPUT_CHECK_FAILED)
            if self._name_check:
                said = effective_spoken_name(job.name, job.spoken_name)
                self._name_check(output, expected, said)
        return output

    def _slot_plan(self, slot: Slot, seconds: float) -> TimingPlan:
        """The timing plan of one name slot: its own length, the shared voice length."""
        return plan_timing(
            round(slot[1] - slot[0], SECONDS_DIGITS),
            self._config.pause_s,
            seconds,
            self._config.timing,
            gap_s=self._config.name_gap_s,
        )

    def _synthesize(self, text: str, sample: Path, out: Path) -> float:
        """Create the new speech; an error, zero length or silence is TTS_FAILED (B2)."""
        try:
            seconds = self._voice.synthesize(text, sample, out)
            unusable = seconds <= 0 or is_silent(out)
        except Exception as exc:
            raise DomainError(FailureCode.TTS_FAILED) from exc
        if unusable:
            raise DomainError(FailureCode.TTS_FAILED)
        return seconds
