"""soft delete for templates, batches and videos (the video library)

Revision ID: 0006
Revises: 0005
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NAME_INDEX = "uq_templates_campaign_id_display_name"
NAME_COLUMNS = ["campaign_id", sa.text("lower(display_name)")]
COLUMNS = (
    ("templates", "deleted_at"),
    ("batches", "deleted_at"),
    ("batch_rows", "video_deleted_at"),
)


def upgrade() -> None:
    for table, column in COLUMNS:
        op.add_column(table, sa.Column(column, sa.DateTime(timezone=True), nullable=True))
    # A deleted template's name is free to use again.
    op.drop_index(NAME_INDEX, table_name="templates")
    op.create_index(
        NAME_INDEX,
        "templates",
        NAME_COLUMNS,
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )


def downgrade() -> None:
    """Fails if a deleted template shares its name with a live one; rename it first."""
    op.drop_index(NAME_INDEX, table_name="templates")
    op.create_index(NAME_INDEX, "templates", NAME_COLUMNS, unique=True)
    for table, column in reversed(COLUMNS):
        op.drop_column(table, column)
