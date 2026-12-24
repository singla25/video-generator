"""Migration 0005 adds the batch's lip sync choice."""

from __future__ import annotations

from alembic.script import ScriptDirectory

from tests.integration.db.test_migration_0002_extra_slots import alembic_config


def test_0005_follows_0004_under_the_head(migration_db_url: str) -> None:
    script = ScriptDirectory.from_config(alembic_config(migration_db_url))
    assert script.get_current_head() == "0006"
    assert script.get_revision("0005").down_revision == "0004"
