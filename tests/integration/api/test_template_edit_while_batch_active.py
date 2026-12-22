"""The name slot is locked while a batch that approved it can still render (A5, C6)."""

from __future__ import annotations

import io
from typing import Any
from uuid import UUID

import pytest
from sqlalchemy import Engine

from tests.integration.api.batch_helpers import (
    approve_preview,
    new_batch,
    post_action,
    running_batch,
    set_batch,
    set_rows,
    start,
    usable_template,
)
from tests.integration.api.conftest import Env
from tests.integration.api.helpers import confirm_slot, set_slot


def template_of(env: Env, batch_id: str) -> str:
    template_id: str = env.client.get(f"/batches/{batch_id}").json()["template_id"]
    return template_id


def analyse(env: Env, template_id: str, query: str = "?force=true") -> Any:
    return env.client.post(f"/templates/{template_id}/analyse{query}", headers=env.csrf)


@pytest.mark.parametrize("status", ["RUNNING", "PAUSED"])
def test_the_slot_cannot_change_while_a_batch_is_active(env: Env, db: Engine, status: str) -> None:
    batch_id = running_batch(env)
    set_batch(db, batch_id, status=status)
    template_id = template_of(env, batch_id)
    for response in (set_slot(env, template_id, 2.0, 2.6), analyse(env, template_id)):
        assert response.status_code == 409, response.text
        assert response.json()["code"] == "TEMPLATE_BUSY"
    template = env.client.get(f"/templates/{template_id}").json()
    assert template["slot_confirmed"] is True


@pytest.mark.parametrize("status", ["DRAFT", "COMPLETED", "CANCELLED"])
def test_the_slot_can_change_otherwise(env: Env, db: Engine, status: str) -> None:
    template_id = usable_template(env)
    batch_id = new_batch(env, template_id=template_id)
    set_batch(db, batch_id, status=status)
    assert set_slot(env, template_id, 2.0, 2.6).status_code == 200


@pytest.mark.parametrize("path", ["retry-failed", "rows/2/retry"])
def test_retry_refuses_a_slot_nobody_previewed(env: Env, db: Engine, path: str) -> None:
    template_id = usable_template(env)
    batch_id = new_batch(env, template_id=template_id)
    approve_preview(env, batch_id)
    assert start(env, batch_id).status_code == 200
    set_rows(db, batch_id, [2], status="FAILED", failure_code="TTS_FAILED")
    set_batch(db, batch_id, status="COMPLETED")
    assert set_slot(env, template_id, 2.0, 2.6).status_code == 200
    assert confirm_slot(env, template_id).status_code == 200
    queued = len(env.queue.rows)
    response = post_action(env, batch_id, path)
    assert response.status_code == 409, response.text
    assert response.json()["code"] == "TEMPLATE_CHANGED"
    assert len(env.queue.rows) == queued
    assert set_slot(env, template_id, 1.0, 1.6).status_code == 200
    assert confirm_slot(env, template_id).status_code == 200
    assert post_action(env, batch_id, path).status_code == 200


def test_a_preview_finished_after_its_batch_was_deleted_is_removed(env: Env) -> None:
    """The preview shows a person's name; no database row would ever point to it again."""
    batch_id = new_batch(env)
    assert env.client.delete(f"/batches/{batch_id}", headers=env.csrf).status_code == 204
    key = env.storage.write(f"previews/{batch_id}.mp4", io.BytesIO(b"PREVIEW-BYTES"))
    env.app.state.container.batches.preview_rendered(UUID(batch_id), key)
    assert key not in env.storage.files
