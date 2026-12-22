"""PUT /batches/{id}/rows/{row}/spoken-name: a human corrects one row's spelling (BL-13)."""

from __future__ import annotations

from typing import Any

import pytest
from sqlalchemy import Engine

from tests.integration.api.batch_helpers import (
    approve_preview,
    new_batch,
    people,
    post_action,
    running_batch,
    set_rows,
)
from tests.integration.api.conftest import Env


def put(env: Env, batch_id: str, row: int, spoken: str, **kwargs: Any) -> Any:
    kwargs.setdefault("headers", env.csrf)
    url = f"/batches/{batch_id}/rows/{row}/spoken-name"
    return env.client.put(url, json={"spoken_name": spoken}, **kwargs)


def spoken_of(env: Env, batch_id: str, number: int) -> str | None:
    rows = env.client.get(f"/batches/{batch_id}/rows").json()["rows"]
    value: str | None = next(r for r in rows if r["row_number"] == number)["spoken_name"]
    return value


def test_a_spelling_is_stored_and_the_approval_stays(env: Env) -> None:
    batch_id = new_batch(env, people(3))
    approve_preview(env, batch_id)
    response = put(env, batch_id, 3, "  कबीर  ")
    assert response.status_code == 200, response.text
    assert response.json()["spoken_name"] == "कबीर"
    assert spoken_of(env, batch_id, 3) == "कबीर"
    assert env.client.get(f"/batches/{batch_id}").json()["preview"]["approved"] is True


def test_a_paused_batch_can_be_corrected(env: Env) -> None:
    batch_id = running_batch(env, people(3))
    post_action(env, batch_id, "pause")
    assert put(env, batch_id, 3, "कबीर").status_code == 200


def test_a_running_batch_is_refused(env: Env) -> None:
    batch_id = running_batch(env, people(3))
    response = put(env, batch_id, 3, "कबीर")
    assert response.status_code == 409
    assert response.json()["code"] == "INVALID_STATE"


def test_a_row_that_already_has_a_video_is_refused(env: Env, db: Engine) -> None:
    batch_id = running_batch(env, people(3))
    post_action(env, batch_id, "pause")
    set_rows(db, batch_id, [3], status="COMPLETED")
    assert put(env, batch_id, 3, "कबीर").status_code == 409


def test_the_preview_row_is_confirmed_in_the_preview_not_here(env: Env) -> None:
    """Its render uses the confirmed preview spelling, so a change here would do nothing."""
    batch_id = new_batch(env, people(3))
    approve_preview(env, batch_id)
    response = put(env, batch_id, 2, "कबीर")
    assert response.status_code == 409
    assert response.json()["code"] == "PREVIEW_ROW_SPELLING"


@pytest.mark.parametrize("bad", ["", "   ", "क" * 41, "<b>", "12345"])
def test_an_unusable_spelling_is_refused(env: Env, bad: str) -> None:
    batch_id = new_batch(env, people(3))
    assert put(env, batch_id, 3, bad).status_code == 422
    assert spoken_of(env, batch_id, 3) is None


def test_an_unknown_row_is_404_and_csrf_is_required(env: Env) -> None:
    batch_id = new_batch(env, people(3))
    assert put(env, batch_id, 99, "कबीर").status_code == 404
    assert put(env, batch_id, 3, "कबीर", headers={}).status_code == 403
