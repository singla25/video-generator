"""A batch left paused for longer than the retention period is deleted (approved 2026-12-22)."""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import Engine

from tests.integration.api.batch_helpers import post_action, running_batch, set_batch
from tests.integration.api.conftest import Env

DAY = timedelta(days=1)


def purge(env: Env) -> int:
    return int(env.app.state.container.batches.run_retention())


def exists(env: Env, batch_id: str) -> bool:
    return bool(env.client.get(f"/batches/{batch_id}").status_code == 200)


def paused_batch(env: Env) -> str:
    batch_id = running_batch(env)
    assert post_action(env, batch_id, "pause").status_code == 200
    return batch_id


def test_a_batch_paused_for_more_than_thirty_days_is_deleted(env: Env) -> None:
    batch_id = paused_batch(env)
    env.advance(days=30)
    assert purge(env) == 0
    env.advance(seconds=1)
    assert purge(env) == 1
    assert not exists(env, batch_id)


def test_resuming_resets_the_clock(env: Env) -> None:
    batch_id = paused_batch(env)
    env.advance(days=29)
    assert post_action(env, batch_id, "resume").status_code == 200
    assert post_action(env, batch_id, "pause").status_code == 200
    env.advance(days=29)
    assert purge(env) == 0
    assert exists(env, batch_id)


def test_a_pause_with_no_recorded_time_counts_from_the_first_pass(env: Env, db: Engine) -> None:
    """Paused by a provider rule, or before this change: never deleted earlier than promised."""
    batch_id = running_batch(env)
    set_batch(db, batch_id, status="PAUSED", started_at=env.clock.now() - 90 * DAY)
    assert purge(env) == 0
    env.advance(days=30, seconds=1)
    assert purge(env) == 1
    assert not exists(env, batch_id)
