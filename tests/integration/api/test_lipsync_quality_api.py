"""The higher quality lip sync at upload and in the time estimate (ADR-015)."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import Engine

from tests.integration.api.batch_helpers import (
    HEADER,
    csv_bytes,
    people,
    set_batch,
    usable_template,
)
from tests.integration.api.conftest import Env
from tests.integration.api.provider_helpers import (
    add_measured_runs,
    build_env,
    demo_batch,
    listed,
)
from vidgen.settings import Settings


@pytest.fixture
def env(db: Engine, test_db_url: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Env:
    monkeypatch.setattr(Settings, "lipsync_high_available", property(lambda _: True))
    return build_env(db, test_db_url, tmp_path, monkeypatch)


def upload(env: Env, **extra: str) -> int:
    data = {
        "template_id": usable_template(env),
        "name_column": "Name",
        "id_column": "ID",
        "lipsync_quality": "high",
        **extra,
    }
    body = csv_bytes([list(HEADER), *people(3)])
    files = {"sheet": ("sheet.csv", body, "application/octet-stream")}
    return env.client.post("/batches", files=files, data=data, headers=env.csrf).status_code


def test_high_quality_is_accepted_for_demo_data(env: Env) -> None:
    assert upload(env, data_class="demo", confirm_demo="true") == 201


@pytest.mark.parametrize("extra", [{}, {"data_class": "real"}])
def test_high_quality_is_refused_for_real_data(env: Env, extra: dict[str, str]) -> None:
    """Its face models are licensed for non-commercial research only."""
    assert upload(env, **extra) == 422


def test_estimates_only_count_runs_of_the_same_lip_sync_quality(env: Env, db: Engine) -> None:
    add_measured_runs(env, db, "local-mac", seconds=7.0, cost=0.0)
    batch_id = demo_batch(env)
    set_batch(db, batch_id, lipsync_quality="high")
    assert listed(env, batch_id, "local-mac")["estimate"] is None
    slow = add_measured_runs(env, db, "local-mac", seconds=90.0, cost=0.0)
    set_batch(db, slow, lipsync_quality="high")
    assert listed(env, batch_id, "local-mac")["estimate"]["seconds_per_video"] == 90.0
    standard = demo_batch(env)
    assert listed(env, standard, "local-mac")["estimate"]["seconds_per_video"] == 7.0
