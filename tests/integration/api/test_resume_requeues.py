"""Resume queues the waiting rows again, because a paused batch holds no jobs (AC13)."""

from __future__ import annotations

from sqlalchemy import Engine

from tests.integration.api.batch_helpers import (
    get_batch,
    people,
    post_action,
    row_ids,
    running_batch,
    set_rows,
)
from tests.integration.api.conftest import Env


def test_resume_queues_every_waiting_row_and_no_finished_one(env: Env, db: Engine) -> None:
    batch_id = running_batch(env, people(3))
    post_action(env, batch_id, "pause")
    set_rows(db, batch_id, [2], status="COMPLETED")
    env.queue.rows.clear()
    assert post_action(env, batch_id, "resume").status_code == 200
    ids = row_ids(db, batch_id)
    assert sorted(row for _, row in env.queue.rows) == sorted([ids[3], ids[4]])


def test_resume_completes_a_batch_whose_last_row_finished_while_paused(
    env: Env, db: Engine
) -> None:
    """Without this the batch would stay RUNNING for ever: no job is left to complete it."""
    batch_id = running_batch(env, people(2))
    post_action(env, batch_id, "pause")
    set_rows(db, batch_id, [2, 3], status="COMPLETED")
    env.queue.rows.clear()
    response = post_action(env, batch_id, "resume")
    assert response.status_code == 200
    assert response.json()["status"] == "COMPLETED"
    assert get_batch(env, batch_id)["status"] == "COMPLETED"
    assert env.queue.rows == []
    assert any(key.endswith("/manifest.csv") for key in env.storage.files)
