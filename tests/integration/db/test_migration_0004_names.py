"""Migration 0004 adds templates.display_name and batches.title (both nullable, additive only)."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import Engine, create_engine, text

from tests.integration.db.test_migration_0002_extra_slots import _reset, alembic_config
from tests.integration.db.test_migration_0003_providers import columns, insert_batch_at_0002


@pytest.fixture
def engine(migration_db_url: str) -> Iterator[Engine]:
    eng = create_engine(migration_db_url)
    _reset(eng)
    yield eng
    _reset(eng)
    eng.dispose()


def test_head_is_0004_and_it_follows_0003(migration_db_url: str) -> None:
    script = ScriptDirectory.from_config(alembic_config(migration_db_url))
    assert script.get_current_head() == "0004"
    assert script.get_revision("0004").down_revision == "0003"


def test_old_data_survives_upgrade_and_downgrade(engine: Engine, migration_db_url: str) -> None:
    config = alembic_config(migration_db_url)
    command.upgrade(config, "0002")
    insert_batch_at_0002(engine)
    command.upgrade(config, "0004")
    assert columns(engine, "templates")["display_name"]["nullable"] is True
    assert columns(engine, "batches")["title"]["nullable"] is True
    with engine.connect() as conn:
        assert conn.execute(text("SELECT display_name FROM templates")).scalar_one() is None
    command.downgrade(config, "0003")
    assert "display_name" not in columns(engine, "templates")
    assert "title" not in columns(engine, "batches")
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM batches")).scalar_one() == 1
