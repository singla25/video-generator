"""A row whose worker crashed is taken over as soon as its lease runs out (not after 11 minutes).

Found in a real run on the Mac (2026-12-23): after the worker was killed mid-batch the page sat
at 90 % for about 15 minutes.
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import timedelta
from uuid import UUID

from sqlalchemy import Engine

from tests.integration.worker.world import World, build_world
from vidgen.domain.outcomes import RowOutcomeKind
from vidgen.worker.runner import QUEUE_MAINTENANCE_CHANCE

ROW = 2


class FakeLeases:
    """In-memory leases: ``alive`` holds the rows some worker is still rendering."""

    def __init__(self) -> None:
        self.alive: set[UUID] = set()
        self.seen_while_rendering: list[bool] = []

    @contextmanager
    def hold(self, row_id: UUID) -> Iterator[None]:
        self.alive.add(row_id)
        try:
            yield
        finally:
            self.alive.discard(row_id)

    def held(self, row_id: UUID) -> bool:
        return row_id in self.alive


def crashed_world(engine: Engine, age: timedelta) -> tuple[World, FakeLeases]:
    """A world whose only row was left PROCESSING ``age`` ago by a worker."""
    world = build_world(engine)
    leases = FakeLeases()
    world.renderer._leases = leases
    world.set_rows([ROW], status="PROCESSING", attempts=1, started_at=world.clock.now() - age)
    return world, leases


def render(world: World) -> RowOutcomeKind:
    return world.renderer.render(world.batch_id, world.rows[ROW]).kind


def test_a_row_without_a_lease_is_taken_over_after_the_grace_time(db: Engine) -> None:
    """Positive: the owner is gone, so there is no reason to wait for the row timeout."""
    world, _ = crashed_world(db, timedelta(seconds=31))

    assert render(world) is RowOutcomeKind.COMPLETED
    assert world.row(ROW)["attempts"] == 2


def test_a_row_with_a_live_lease_is_left_alone(db: Engine) -> None:
    """Negative: a long render by a running worker is never started twice."""
    world, leases = crashed_world(db, timedelta(seconds=300))
    leases.alive.add(world.rows[ROW])

    assert render(world) is RowOutcomeKind.BUSY
    assert world.row(ROW)["attempts"] == 1


def test_a_row_claimed_a_moment_ago_is_left_alone(db: Engine) -> None:
    """Edge: the other worker may not have written its lease yet."""
    world, _ = crashed_world(db, timedelta(seconds=5))

    assert render(world) is RowOutcomeKind.BUSY


def test_the_lease_is_held_while_rendering_and_released_after(db: Engine) -> None:
    world = build_world(db)
    leases = FakeLeases()
    world.renderer._leases = leases
    row_id = world.rows[ROW]
    real = world.voice.synthesize

    def synthesize(*args: object) -> float:
        leases.seen_while_rendering.append(leases.held(row_id))
        return real(*args)  # type: ignore[arg-type]

    world.voice.synthesize = synthesize  # type: ignore[method-assign]

    assert render(world) is RowOutcomeKind.COMPLETED
    assert leases.seen_while_rendering == [True]
    assert not leases.alive


def test_the_worker_hands_dead_workers_jobs_back_often() -> None:
    """The library default left a crashed worker's queued rows waiting for about 5 minutes."""
    assert QUEUE_MAINTENANCE_CHANCE >= 100_000
