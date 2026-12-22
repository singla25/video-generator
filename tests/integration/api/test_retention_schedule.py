"""Retention schedule with the real DB-backed service (C-10).

``build_retention_job(settings)`` is built over the test database and a temp storage root (local
disk), the way the worker does it. The job uses the system clock, so batch ages are set relative
to the real now, with a one-minute margin around the cutoff instead of the exact boundary (the
exact boundary is covered with a fake clock in test_batches_delete_retention.py).
"""

from __future__ import annotations

import io
import logging
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from uuid import UUID

import pytest
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from tests.integration.api.batch_helpers import (
    approve_preview,
    create_batch,
    finish_row,
    people,
    set_batch,
    start,
    table_count,
    usable_template,
)
from tests.integration.api.conftest import Env, EnvFactory
from vidgen.infrastructure.db.models import AuditLog, Batch, BatchRow
from vidgen.infrastructure.storage.local import LocalStorage, StorageError
from vidgen.services.batch_retention import BatchRetention
from vidgen.worker.retention_wiring import build_retention_job

DAY = timedelta(days=1)
MARGIN = timedelta(minutes=1)
OLD = 30 * DAY + MARGIN
YOUNG = 30 * DAY - MARGIN
UNICODE_FOLDER = "विद्यालय-२०२६-😀"


class Made:
    """A batch made through the API, with the stored keys that belong to it only."""

    def __init__(self, batch_id: str, keys: set[str]) -> None:
        self.id = batch_id
        self.keys = keys


def make_batch(env: Env, db: Engine, template_id: str, *, age: timedelta, folder: str) -> Made:
    """A started batch that finished ``age`` ago, with sheet, preview, manifest and one output."""
    before = set(env.storage.files)
    batch_id = create_batch(env, template_id, people(1)).json()["id"]
    approve_preview(env, batch_id)
    assert start(env, batch_id, key=f"k-{batch_id}", folder=folder).status_code == 200
    with Session(db) as session:
        stored = session.scalar(select(Batch.folder_name).where(Batch.id == UUID(batch_id)))
    assert stored
    env.storage.write(f"{stored}/manifest.csv", io.BytesIO(b"Canary,CANARY1"))
    out = env.storage.write(f"{stored}/out.mp4", io.BytesIO(b"OUT"))
    finished = datetime.now(UTC) - age
    finish_row(db, batch_id, 2, at=finished, output_key=out)
    set_batch(db, batch_id, status="COMPLETED", finished_at=finished)
    return Made(batch_id, set(env.storage.files) - before)


def mirror_to_disk(env: Env) -> LocalStorage:
    """Copy every in-memory file to the settings' storage root, where the real job looks."""
    disk = LocalStorage(env.settings.storage_root)
    for key, data in env.storage.files.items():
        assert disk.write(key, io.BytesIO(data)) == key
    return disk


def batch_ids(db: Engine) -> set[str]:
    """Ids of the batches still in the database."""
    with Session(db) as session:
        return {str(i) for i in session.scalars(select(Batch.id))}


def audit_rows(db: Engine) -> list[AuditLog]:
    """BATCH_DELETED audit entries, oldest first."""
    with Session(db) as session:
        stmt = select(AuditLog).where(AuditLog.action == "BATCH_DELETED").order_by(AuditLog.id)
        return list(session.scalars(stmt))


def on_disk(disk: LocalStorage, keys: set[str]) -> set[str]:
    """Which of ``keys`` still exist on the local disk."""
    return {k for k in keys if disk.exists(k)}


@pytest.fixture
def world(env: Env, db: Engine) -> Callable[..., list[Made]]:
    """Factory: ``world(old=1, young=1)`` makes batches of those ages, mirrored to disk."""
    template_id = usable_template(env)

    def build(**ages: timedelta) -> list[Made]:
        made = [
            make_batch(env, db, template_id, age=age, folder=f"{UNICODE_FOLDER}-{name}")
            for name, age in ages.items()
        ]
        mirror_to_disk(env)
        return made

    return build


# ---- the real service is reached through the job ---------------------------------------


def test_an_old_batch_is_deleted_with_rows_files_and_a_system_audit_entry(
    env: Env, db: Engine, world: Callable[..., list[Made]]
) -> None:
    (old,) = world(old=OLD)
    disk = LocalStorage(env.settings.storage_root)
    assert on_disk(disk, old.keys) == old.keys
    assert build_retention_job(env.settings)() == 1
    assert old.id not in batch_ids(db)
    assert table_count(db, BatchRow) == 0
    assert on_disk(disk, old.keys) == set()
    (entry,) = audit_rows(db)
    assert entry.actor == "system"
    assert entry.details["reason"] == "retention"
    assert entry.details["batch_id"] == old.id


def test_a_batch_just_inside_the_period_is_kept_and_one_just_outside_goes(
    env: Env, db: Engine, world: Callable[..., list[Made]]
) -> None:
    old, young = world(old=OLD, young=YOUNG)
    disk = LocalStorage(env.settings.storage_root)
    assert build_retention_job(env.settings)() == 1
    assert batch_ids(db) == {young.id}
    assert on_disk(disk, young.keys) == young.keys
    assert on_disk(disk, old.keys) == set()


def test_the_retention_period_comes_from_settings(
    make_env: EnvFactory, db: Engine, tmp_path: Path
) -> None:
    env = make_env(retention_days=7)
    template_id = usable_template(env)
    kept = make_batch(env, db, template_id, age=6 * DAY, folder="seven-a")
    gone = make_batch(env, db, template_id, age=8 * DAY, folder="seven-b")
    mirror_to_disk(env)
    assert build_retention_job(env.settings)() == 1
    assert batch_ids(db) == {kept.id}
    assert gone.id not in batch_ids(db)


def test_unicode_folder_names_are_cleaned_from_disk(
    env: Env, db: Engine, world: Callable[..., list[Made]]
) -> None:
    (old,) = world(old=OLD)
    assert any(UNICODE_FOLDER in key for key in old.keys)
    build_retention_job(env.settings)()
    assert on_disk(LocalStorage(env.settings.storage_root), old.keys) == set()


# ---- idempotent ------------------------------------------------------------------------


def test_running_the_job_twice_deletes_once_and_audits_once(
    env: Env, db: Engine, world: Callable[..., list[Made]]
) -> None:
    world(old=OLD, young=YOUNG)
    job = build_retention_job(env.settings)
    assert job() == 1
    audits = len(audit_rows(db))
    assert job() == 0
    assert len(audit_rows(db)) == audits == 1


def test_a_batch_deleted_by_someone_else_between_listing_and_deleting_is_skipped(
    env: Env,
    db: Engine,
    world: Callable[..., list[Made]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    first, second = world(a=OLD, b=OLD + DAY)
    original = BatchRetention.delete
    raced: list[str] = []

    def racing_delete(self: BatchRetention, batch_id: UUID, **kwargs: object) -> None:
        if not raced:  # the admin deletes the first listed batch just before the job does
            raced.append(str(batch_id))
            env.client.delete(f"/batches/{batch_id}", headers=env.csrf)
        original(self, batch_id, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(BatchRetention, "delete", racing_delete)
    assert build_retention_job(env.settings)() == 1
    assert batch_ids(db) == set()
    assert raced[0] in {first.id, second.id}


# ---- failures --------------------------------------------------------------------------


def test_a_storage_failure_on_one_batch_does_not_stop_the_others(
    env: Env,
    db: Engine,
    world: Callable[..., list[Made]],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    stuck, fine = world(stuck=OLD, fine=OLD)
    original = LocalStorage.delete

    def flaky(self: LocalStorage, key: str) -> None:
        if key in stuck.keys:
            raise StorageError
        original(self, key)

    monkeypatch.setattr(LocalStorage, "delete", flaky)
    assert build_retention_job(env.settings)() == 2
    assert batch_ids(db) == set()
    assert on_disk(LocalStorage(env.settings.storage_root), fine.keys) == set()


def test_a_database_failure_is_logged_and_the_job_returns_zero(
    env: Env,
    world: Callable[..., list[Made]],
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    world(old=OLD)

    def boom(self: BatchRetention) -> int:
        raise RuntimeError(UNICODE_FOLDER)

    monkeypatch.setattr(BatchRetention, "run_retention", boom)
    with caplog.at_level(logging.INFO):
        assert build_retention_job(env.settings)() == 0
    text = "\n".join(caplog.handler.format(r) for r in caplog.records)
    assert any(r.levelno == logging.ERROR for r in caplog.records)
    assert "RuntimeError" in text
    assert UNICODE_FOLDER not in text


# ---- edges -----------------------------------------------------------------------------


def test_no_batches_at_all_returns_zero_and_audits_nothing(env: Env, db: Engine) -> None:
    assert build_retention_job(env.settings)() == 0
    assert audit_rows(db) == []


def test_empty_storage_root_is_fine_when_the_files_are_already_gone(
    env: Env, db: Engine, world: Callable[..., list[Made]]
) -> None:
    (old,) = world(old=OLD)
    disk = LocalStorage(env.settings.storage_root)
    for key in old.keys:
        disk.delete(key)
    assert build_retention_job(env.settings)() == 1
    assert batch_ids(db) == set()


def test_a_very_long_retention_period_keeps_everything(make_env: EnvFactory, db: Engine) -> None:
    env = make_env(retention_days=36500)
    old = make_batch(env, db, usable_template(env), age=3000 * DAY, folder="ancient")
    mirror_to_disk(env)
    assert build_retention_job(env.settings)() == 0
    assert batch_ids(db) == {old.id}
    assert on_disk(LocalStorage(env.settings.storage_root), old.keys) == old.keys
