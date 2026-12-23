"""Dramatiq actors that run row and preview renders (ADR-002, B8).

The actors are thin: they call the ``RowRenderer`` and translate its outcome into queue
behaviour. Retries are sent explicitly with the configured delay, so the attempt counting stays
in the database and a retried message never doubles the backoff.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING
from uuid import UUID

from dramatiq import Actor, Broker

from vidgen.domain.outcomes import RowOutcomeKind
from vidgen.infrastructure.queue.dramatiq_queue import (
    DEFAULT_QUEUE,
    PREVIEW_ACTOR_NAME,
    ROW_ACTOR_NAME,
    SPELLING_ACTOR_NAME,
    VOICES_ACTOR_NAME,
    forget_job,
)
from vidgen.services.render_row import RowOutcome, RowRenderer
from vidgen.services.speech_cache import VoicesFirst
from vidgen.services.spelling_filler import SpellingFiller

if TYPE_CHECKING:
    from vidgen.settings import Settings

MS_PER_SECOND = 1000


@dataclass(frozen=True)
class WorkerConfig:
    """Queue and retry options (B8: 600 s limit, one retry after 10 s)."""

    queue_name: str = DEFAULT_QUEUE
    max_retries: int = 1
    retry_delay_ms: int = 10_000
    time_limit_ms: int = 600_000
    pause_poll_ms: int = 5_000

    @classmethod
    def from_settings(cls, settings: Settings) -> WorkerConfig:
        """Build the options from application settings."""
        return cls(
            queue_name=settings.queue_name,
            max_retries=settings.max_retries,
            retry_delay_ms=settings.retry_delay_seconds * MS_PER_SECOND,
            time_limit_ms=settings.row_timeout_seconds * MS_PER_SECOND,
            pause_poll_ms=settings.pause_poll_seconds * MS_PER_SECOND,
        )


@dataclass(frozen=True)
class WorkerActors:
    """The registered actors."""

    render_row: Actor[..., None]
    render_preview: Actor[..., None]
    spell_rows: Actor[..., None] | None = None
    speak_rows: Actor[..., None] | None = None


def register_actors(
    broker: Broker,
    renderer: RowRenderer,
    config: WorkerConfig,
    spelling_filler: SpellingFiller | None = None,
    voices: VoicesFirst | None = None,
) -> WorkerActors:
    """Register the row and preview actors (and the spelling and voice actors, when given)."""
    options = {
        "max_retries": config.max_retries,
        "min_backoff": config.retry_delay_ms,
        "time_limit": config.time_limit_ms,
    }

    def row_job(batch_id: str, row_id: str) -> None:
        outcome = renderer.render(UUID(batch_id), UUID(row_id))
        if outcome.kind is RowOutcomeKind.DEFERRED:
            # The batch is paused: holding the job would send it round the queue every few
            # seconds. Resume (or a provider change) queues the waiting rows again.
            forget_job(broker, UUID(row_id))
            return
        _again(row_actor, outcome, config, {"batch_id": batch_id, "row_id": row_id})

    def preview_job(batch_id: str, row_id: str, attempt: int = 1) -> None:
        outcome = renderer.render_preview(UUID(batch_id), UUID(row_id), attempt)
        kwargs = {"batch_id": batch_id, "row_id": row_id, "attempt": attempt + 1}
        _again(preview_actor, outcome, config, kwargs)

    row_actor = Actor(
        row_job,
        broker=broker,
        actor_name=ROW_ACTOR_NAME,
        queue_name=config.queue_name,
        priority=0,
        options=dict(options),
    )
    preview_actor = Actor(
        preview_job,
        broker=broker,
        actor_name=PREVIEW_ACTOR_NAME,
        queue_name=config.queue_name,
        priority=0,
        options=dict(options),
    )
    spell_actor = None
    if spelling_filler is not None:
        filler = spelling_filler

        def spell_job(batch_id: str) -> None:
            filler.fill_missing(UUID(batch_id))

        spell_actor = Actor(
            spell_job,
            broker=broker,
            actor_name=SPELLING_ACTOR_NAME,
            queue_name=config.queue_name,
            priority=0,
            options={"max_retries": 0, "time_limit": config.time_limit_ms * 6},
        )
    voices_actor = None
    if voices is not None:
        speaker = voices

        def voices_job(batch_id: str, row_ids: list[str]) -> None:
            speaker.speak_rows(UUID(batch_id), [UUID(row_id) for row_id in row_ids])

        voices_actor = Actor(
            voices_job,
            broker=broker,
            actor_name=VOICES_ACTOR_NAME,
            queue_name=config.queue_name,
            priority=0,
            options={"max_retries": 0, "time_limit": config.time_limit_ms * 2},
        )
    return WorkerActors(row_actor, preview_actor, spell_actor, voices_actor)


def _again(
    actor: Actor[..., None], outcome: RowOutcome, config: WorkerConfig, kwargs: dict[str, object]
) -> None:
    """Send the same job again later when the outcome asks for it."""
    if outcome.kind is RowOutcomeKind.RETRY:
        actor.send_with_options(kwargs=kwargs, delay=int(outcome.delay_s * MS_PER_SECOND))
    elif outcome.kind is RowOutcomeKind.BUSY:
        # A busy row is re-checked later: if its worker died, the row becomes stale and is
        # taken over.
        actor.send_with_options(kwargs=kwargs, delay=config.pause_poll_ms)
