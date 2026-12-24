"""Migration 0006 adds soft delete for templates, batches and videos."""

from __future__ import annotations

from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, inspect

from tests.integration.db.test_migration_0002_extra_slots import alembic_config

NEW = (("templates", "deleted_at"), ("batches", "deleted_at"), ("batch_rows", "video_deleted_at"))


def columns(url: str) -> set[tuple[str, str]]:
    engine = create_engine(url)
    try:
        found = inspect(engine)
        return {(table, c["name"]) for table, _ in NEW for c in found.get_columns(table)}
    finally:
        engine.dispose()


def test_head_is_0006_and_it_follows_0005(migration_db_url: str) -> None:
    script = ScriptDirectory.from_config(alembic_config(migration_db_url))
    assert script.get_current_head() == "0006"
    assert script.get_revision("0006").down_revision == "0005"


def test_upgrade_adds_the_columns_and_downgrade_removes_them(migration_db_url: str) -> None:
    config = alembic_config(migration_db_url)
    command.upgrade(config, "head")
    assert set(NEW) <= columns(migration_db_url)
    command.downgrade(config, "0005")
    assert not set(NEW) & columns(migration_db_url)
    command.upgrade(config, "head")
    assert set(NEW) <= columns(migration_db_url)
