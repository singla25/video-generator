"""The "job is still queued" marker must outlast the wait in a long queue (real Redis)."""

from __future__ import annotations

import os
from collections.abc import Iterator
from uuid import uuid4

import pytest
from dramatiq.brokers.redis import RedisBroker

from vidgen.infrastructure.queue.dramatiq_queue import (
    LIVE_KEY_PREFIX,
    LIVE_TTL_SECONDS,
    DramatiqJobQueue,
    forget_job,
)

REDIS_URL = os.environ.get("VIDGEN_REDIS_URL", "redis://127.0.0.1:6379/0")
ROWS = 500
SECONDS_PER_ROW_AT_LEAST = 60


@pytest.fixture
def broker() -> Iterator[RedisBroker]:
    """A real broker; each test uses its own queue, which is removed afterwards."""
    real = RedisBroker(url=REDIS_URL)  # type: ignore[no-untyped-call]
    yield real
    for name in real.queues:
        real.flush(name)  # type: ignore[no-untyped-call]
    real.close()


def test_the_last_rows_of_a_long_batch_are_still_marked_when_their_turn_comes(
    broker: RedisBroker,
) -> None:
    queue = DramatiqJobQueue(broker, queue_name=f"q-{uuid4().hex}")
    rows = [uuid4() for _ in range(ROWS)]
    queue.enqueue_rows(uuid4(), rows)
    first, last = (broker.client.ttl(f"{LIVE_KEY_PREFIX}{r}") for r in (rows[0], rows[-1]))
    broker.client.delete(*(f"{LIVE_KEY_PREFIX}{r}" for r in rows))
    assert first >= LIVE_TTL_SECONDS - 5
    assert last >= LIVE_TTL_SECONDS + (ROWS - 1) * SECONDS_PER_ROW_AT_LEAST


def test_a_dropped_job_is_no_longer_marked(broker: RedisBroker) -> None:
    queue = DramatiqJobQueue(broker, queue_name=f"q-{uuid4().hex}")
    row = uuid4()
    queue.enqueue_rows(uuid4(), [row])
    assert queue.has_live_job(row)
    forget_job(broker, row)
    assert not queue.has_live_job(row)
