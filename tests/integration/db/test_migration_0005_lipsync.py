"""Migration 0005 adds the batch's lip sync choice."""

from __future__ import annotations

from alembic.script import ScriptDirectory

from tests.integration.db.test_migration_0002_extra_slots import alembic_config


def test_head_is_0005_and_it_follows_0004(migration_db_url: str) -> None:
    script = ScriptDirectory.from_config(alembic_config(migration_db_url))
    assert script.get_current_head() == "0005"
    assert script.get_revision("0005").down_revision == "0004"
