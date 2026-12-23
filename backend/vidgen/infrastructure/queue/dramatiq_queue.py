"""Dramatiq adapter for the ``JobQueue`` port (ADR-002).

Messages carry ids only (never names or IDs), because queue payloads are visible in Redis (C5).
The API only sends messages by actor name, so it needs no access to the worker code.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

import dramatiq
from dramatiq import Broker

ROW_ACTOR_NAME = "render_row"
PREVIEW_ACTOR_NAME = "render_preview"
SPELLING_ACTOR_NAME = "spell_rows"
VOICES_ACTOR_NAME = "speak_rows"
DEFAULT_QUEUE = "vidgen"
REDIS_NAMESPACE = "dramatiq"
LIVE_KEY_PREFIX = "vidgen:job:"
LIVE_TTL_SECONDS = 6 * 3600  # covers the render and retries; a flush clears the marker too
# Added per message ahead in the queue, so that the marker outlasts the wait in a long batch.
# Generous against the 15 to 85 s per row measured on the Mac.
WAIT_SECONDS_PER_MESSAGE = 120


class DramatiqJobQueue:
    """Enqueues row and preview render jobs on a Dramatiq broker."""

    def __init__(self, broker: Broker, *, queue_name: str = DEFAULT_QUEUE) -> None:
        self._broker = broker
        self._queue = queue_name
        broker.declare_queue(queue_name)
        self._local_live: set[UUID] = set()  # used only by brokers without Redis (tests)

    def enqueue_preview(self, batch_id: UUID, row_id: UUID, queue_name: str | None = None) -> None:
        """Queue the preview render of one row (None = this adapter's own queue)."""
        self._send(PREVIEW_ACTOR_NAME, batch_id, row_id, queue_name)

    def enqueue_rows(
        self, batch_id: UUID, row_ids: list[UUID], queue_name: str | None = None
    ) -> None:
        """Queue one render job per row on ``queue_name`` (None = own queue)."""
        ahead = self.depth(queue_name)
        for position, row_id in enumerate(row_ids, start=ahead):
            self._send(ROW_ACTOR_NAME, batch_id, row_id, queue_name, position)

    def enqueue_spellings(self, batch_id: UUID) -> None:
        """Queue the spelling job of a batch on the default queue (the batch id only)."""
        self._send_batch_job(SPELLING_ACTOR_NAME, {"batch_id": str(batch_id)})

    def enqueue_voices(self, batch_id: UUID, row_ids: list[UUID]) -> None:
        """Queue the job that speaks these rows on the default queue (ids only)."""
        ids = [str(row_id) for row_id in row_ids]
        self._send_batch_job(VOICES_ACTOR_NAME, {"batch_id": str(batch_id), "row_ids": ids})

    def _send_batch_job(self, actor_name: str, kwargs: dict[str, Any]) -> None:
        self._broker.declare_queue(self._queue)
        message: dramatiq.Message[Any] = dramatiq.Message(
            queue_name=self._queue, actor_name=actor_name, args=(), kwargs=kwargs, options={}
        )
        self._broker.enqueue(message)

    def depth(self, queue_name: str | None = None) -> int:
        """Messages waiting in a queue (the queue-depth metric); None = own queue."""
        name = queue_name or self._queue
        client = self._redis()
        if client is not None:  # Redis broker: its ``queues`` is a plain set of names
            return int(client.llen(f"{REDIS_NAMESPACE}:{name}"))
        queues: Any = self._broker.queues  # the in-memory StubBroker maps name -> Queue
        if name not in queues:
            return 0
        return int(queues[name].qsize())

    def has_live_job(self, row_id: UUID) -> bool:
        """True while a message for the row was sent and Redis still remembers it.

        A marker key per row is written on enqueue. A Redis flush or restart loses messages and
        markers together, which is exactly the case this answers.
        """
        client = self._redis()
        if client is None:
            return row_id in self._local_live
        return bool(client.exists(f"{LIVE_KEY_PREFIX}{row_id}"))  # pragma: no cover

    def _redis(self) -> Any:
        return getattr(self._broker, "client", None)

    def _mark_live(self, row_id: UUID, position: int) -> None:
        client = self._redis()
        if client is None:
            self._local_live.add(row_id)
        else:  # pragma: no cover
            ttl = LIVE_TTL_SECONDS + position * WAIT_SECONDS_PER_MESSAGE
            client.set(f"{LIVE_KEY_PREFIX}{row_id}", "1", ex=ttl)

    def _send(
        self,
        actor_name: str,
        batch_id: UUID,
        row_id: UUID,
        queue_name: str | None,
        position: int = 0,
    ) -> None:
        target = queue_name or self._queue
        self._broker.declare_queue(target)  # idempotent; a provider queue is declared on first use
        message: dramatiq.Message[Any] = dramatiq.Message(
            queue_name=target,
            actor_name=actor_name,
            args=(),
            kwargs={"batch_id": str(batch_id), "row_id": str(row_id)},
            options={},
        )
        self._broker.enqueue(message)
        self._mark_live(row_id, position)


def forget_job(broker: Broker, row_id: UUID) -> None:
    """Drop the row's marker after its job was discarded, so recovery can queue it again."""
    client: Any = getattr(broker, "client", None)
    if client is not None:  # the in-memory test broker keeps no markers outside the adapter
        client.delete(f"{LIVE_KEY_PREFIX}{row_id}")
