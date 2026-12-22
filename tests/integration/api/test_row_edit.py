"""PUT /batches/{id}/rows/{row}: correct a row's name, ID or spoken name."""

from __future__ import annotations

import io
from typing import Any

import pytest
from sqlalchemy import Engine

from tests.integration.api.batch_helpers import (
    approve_preview,
    get_batch,
    new_batch,
    people,
    post_action,
    row_status,
    running_batch,
    set_batch,
    set_rows,
)
from tests.integration.api.conftest import Env


def edit(env: Env, batch_id: str, row: int, **values: Any) -> Any:
    body = {"name": "Asha", "voter_id": f"ID{row - 1}", "spoken_name": None} | values
    return env.client.put(f"/batches/{batch_id}/rows/{row}", json=body, headers=env.csrf)


def row_of(env: Env, batch_id: str, number: int) -> dict[str, Any]:
    rows = env.client.get(f"/batches/{batch_id}/rows").json()["rows"]
    found: dict[str, Any] = next(r for r in rows if r["row_number"] == number)
    return found


def completed_batch(env: Env, db: Engine) -> str:
    """Three rows, all made, with a stored video for row 3."""
    batch_id = running_batch(env, people(3))
    key = env.storage.write("done/ID2.mp4", io.BytesIO(b"OLD"))
    set_rows(db, batch_id, [2, 4], status="COMPLETED")
    set_rows(db, batch_id, [3], status="COMPLETED", output_key=key, render_seconds=3.0)
    set_batch(db, batch_id, status="COMPLETED")
    return batch_id


def test_a_draft_row_is_changed(env: Env) -> None:
    batch_id = new_batch(env, people(3))
    response = edit(env, batch_id, 3, name="  आशा ", voter_id=" NEW1 ", spoken_name="आशा")
    assert response.status_code == 200, response.text
    row = row_of(env, batch_id, 3)
    assert (row["name"], row["voter_id"], row["spoken_name"]) == ("आशा", "NEW1", "आशा")


def test_fixing_a_skipped_row_makes_it_waiting(env: Env) -> None:
    batch_id = new_batch(env, [["A", "ID1"], ["", "ID2"]])
    assert edit(env, batch_id, 3).status_code == 200
    assert row_of(env, batch_id, 3)["status"] == "QUEUED"
    assert env.client.get(f"/batches/{batch_id}/report").json()["skipped_rows"] == 0


def test_editing_the_preview_row_of_a_draft_needs_a_new_preview(env: Env) -> None:
    batch_id = new_batch(env, people(3))
    approve_preview(env, batch_id)
    assert edit(env, batch_id, 2).status_code == 200
    assert get_batch(env, batch_id)["preview"]["approved"] is False


def test_editing_another_draft_row_keeps_the_approval(env: Env) -> None:
    batch_id = new_batch(env, people(3))
    approve_preview(env, batch_id)
    edit(env, batch_id, 3)
    assert get_batch(env, batch_id)["preview"]["approved"] is True


def test_a_made_video_is_removed_and_made_again(env: Env, db: Engine) -> None:
    batch_id = completed_batch(env, db)
    before = len(env.queue.rows)
    assert edit(env, batch_id, 3).status_code == 200
    assert "done/ID2.mp4" not in env.storage.files
    assert row_of(env, batch_id, 3)["has_video"] is False
    assert row_status(db, batch_id) == {2: "COMPLETED", 3: "QUEUED", 4: "COMPLETED"}
    assert get_batch(env, batch_id)["status"] == "RUNNING"
    assert len(env.queue.rows) == before + 1


def test_saving_without_a_change_keeps_the_video(env: Env, db: Engine) -> None:
    batch_id = completed_batch(env, db)
    assert edit(env, batch_id, 3, name="Person B", voter_id="ID2").status_code == 200
    assert "done/ID2.mp4" in env.storage.files
    assert get_batch(env, batch_id)["status"] == "COMPLETED"


def test_a_paused_batch_queues_the_row_without_starting(env: Env, db: Engine) -> None:
    batch_id = running_batch(env, people(3))
    post_action(env, batch_id, "pause")
    set_rows(db, batch_id, [3], status="FAILED", failure_code="INTERNAL_ERROR", attempts=3)
    assert edit(env, batch_id, 3).status_code == 200
    assert row_of(env, batch_id, 3)["status"] == "QUEUED"
    assert get_batch(env, batch_id)["status"] == "PAUSED"


def test_a_row_left_out_by_the_video_limit_stays_left_out(env: Env, db: Engine) -> None:
    batch_id = completed_batch(env, db)
    set_rows(db, batch_id, [4], status="SKIPPED", failure_code="NOT_SELECTED")
    assert edit(env, batch_id, 4).status_code == 200
    assert row_of(env, batch_id, 4)["status"] == "SKIPPED"
    assert get_batch(env, batch_id)["status"] == "COMPLETED"


@pytest.mark.parametrize("state", ["RUNNING", "CANCELLED"])
def test_a_running_or_cancelled_batch_is_refused(env: Env, db: Engine, state: str) -> None:
    batch_id = running_batch(env, people(3))
    set_batch(db, batch_id, status=state)
    response = edit(env, batch_id, 3)
    assert response.status_code == 409
    assert response.json()["code"] == "INVALID_STATE"


def test_a_row_being_made_right_now_is_refused(env: Env, db: Engine) -> None:
    batch_id = running_batch(env, people(3))
    post_action(env, batch_id, "pause")
    set_rows(db, batch_id, [3], status="PROCESSING")
    response = edit(env, batch_id, 3)
    assert response.json()["code"] == "ROW_BUSY"


def test_another_rows_id_is_refused(env: Env) -> None:
    batch_id = new_batch(env, people(3))
    response = edit(env, batch_id, 3, voter_id="id1")
    assert response.status_code == 409
    assert response.json()["code"] == "ROW_ID_TAKEN"
    assert row_of(env, batch_id, 3)["voter_id"] == "ID2"


@pytest.mark.parametrize(
    "bad",
    [{"name": ""}, {"name": "<b>"}, {"voter_id": "  "}, {"spoken_name": "123"}, {"name": "क" * 41}],
)
def test_unusable_values_are_refused(env: Env, bad: dict[str, str]) -> None:
    batch_id = new_batch(env, people(3))
    assert edit(env, batch_id, 3, **bad).status_code == 422
    assert row_of(env, batch_id, 3)["name"] == "Person B"


def test_unknown_row_is_404_and_csrf_is_required(env: Env) -> None:
    batch_id = new_batch(env, people(3))
    assert edit(env, batch_id, 99).status_code == 404
    body = {"name": "A", "voter_id": "Z", "spoken_name": None}
    assert env.client.put(f"/batches/{batch_id}/rows/3", json=body).status_code == 403
