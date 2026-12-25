"""The row time limit: the worker interrupts a slow job and the row records a timeout.

Cases: the limit is really switched on in a worker started the way ``run`` starts it (positive);
an interrupted row is retried once and then fails with RENDER_TIMEOUT (negative); a quick job is
left alone (edge).
"""

from __future__ import annotations

import time
from pathlib import Path

import dramatiq
from dramatiq.brokers.stub import StubBroker
from dramatiq.middleware.time_limit import TimeLimitExceeded

from tests.integration.worker.conftest import WorldFactory
from tests.integration.worker.world import CREATOR, PAUSE_S, World
from vidgen.infrastructure.db.row_store import SqlRowStore
from vidgen.services.render_row import RenderConfig, RowOutcomeKind, RowRenderer
from vidgen.worker.threads import start_worker


class Stop(BaseException):
    """Stands for the queue's interrupt, which is not an ``Exception``."""


class HangingLipSync:
    """A lip sync model that is interrupted while it works."""

    def sync(self, *args: object, **kwargs: object) -> None:
        raise Stop


def interrupted_renderer(world: World) -> RowRenderer:
    return RowRenderer(
        row_store_factory=lambda: SqlRowStore(world.factory, world.cipher),
        storage=world.storage,
        voice=world.voice,
        lipsync=HangingLipSync(),  # type: ignore[arg-type]
        encoder=world.encoder,
        quality=world.quality,
        labels=world.labels,
        clock=world.clock,
        config=RenderConfig(creator_entity=CREATOR, pause_s=PAUSE_S),
        preview_sink=world.previews,
        interrupts=(Stop,),
    )


def test_an_interrupted_row_is_retried_once_then_fails_as_too_slow(
    make_world: WorldFactory,
) -> None:
    world = make_world()
    renderer = interrupted_renderer(world)
    first = renderer.render(world.batch_id, world.rows[2])
    second = renderer.render(world.batch_id, world.rows[2])
    assert (first.kind, second.kind) == (RowOutcomeKind.RETRY, RowOutcomeKind.FAILED)
    assert world.row(2)["status"] == "FAILED"
    assert world.row(2)["failure_code"] == "RENDER_TIMEOUT"


def test_a_started_worker_interrupts_a_job_that_runs_past_its_limit(tmp_path: Path) -> None:
    broker = StubBroker()
    seen: list[str] = []

    @dramatiq.actor(broker=broker, time_limit=200, max_retries=0)
    def slow() -> None:
        try:
            end = time.monotonic() + 8
            while time.monotonic() < end:
                time.sleep(0.05)
            seen.append("finished")
        except TimeLimitExceeded:
            seen.append("interrupted")

    @dramatiq.actor(broker=broker, time_limit=5_000, max_retries=0)
    def quick() -> None:
        seen.append("quick")

    worker = start_worker(broker, worker_threads=1)
    try:
        quick.send()
        slow.send()
        broker.join(slow.queue_name)
        worker.join()
    finally:
        worker.stop()
    assert seen == ["quick", "interrupted"]
