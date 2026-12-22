"""PATCH /batches/{id}: give a batch its own name."""

from __future__ import annotations

from typing import Any

import pytest

from tests.integration.api.batch_helpers import get_batch, new_batch, people, running_batch
from tests.integration.api.conftest import Env


def rename(env: Env, batch_id: str, title: str) -> Any:
    return env.client.patch(f"/batches/{batch_id}", json={"title": title}, headers=env.csrf)


def test_a_new_batch_has_no_name_of_its_own(env: Env) -> None:
    assert get_batch(env, new_batch(env, people(2)))["title"] is None


def test_the_name_is_stored_and_can_be_cleared(env: Env) -> None:
    batch_id = running_batch(env, people(2))
    assert rename(env, batch_id, "  Ward 4 ").json()["title"] == "Ward 4"
    assert env.client.get("/batches").json()["batches"][0]["title"] == "Ward 4"
    assert rename(env, batch_id, "").json()["title"] is None


@pytest.mark.parametrize("bad", ["x" * 81, "a\x00b"])
def test_an_unusable_name_is_refused(env: Env, bad: str) -> None:
    assert rename(env, new_batch(env, people(2)), bad).status_code == 422


def test_an_unknown_batch_is_404(env: Env) -> None:
    assert rename(env, "00000000-0000-0000-0000-000000000000", "A").status_code == 404
