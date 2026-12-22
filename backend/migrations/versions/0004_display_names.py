"""Own names: templates.display_name (unique) and batches.title.

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-22

Rules (D-14): additive only. Both columns are nullable, so no existing row changes. The
dropdown name is unique per campaign ignoring case. Downgrade drops exactly what was added.
"""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None

INDEX = "uq_templates_campaign_id_display_name"


def upgrade() -> None:
    """Add the two name columns and the uniqueness rule."""
    op.add_column("templates", sa.Column("display_name", sa.String(60), nullable=True))
    op.create_index(
        INDEX, "templates", ["campaign_id", sa.text("lower(display_name)")], unique=True
    )
    op.add_column("batches", sa.Column("title", sa.String(80), nullable=True))


def downgrade() -> None:
    """Drop the columns and the index; nothing else changes."""
    op.drop_column("batches", "title")
    op.drop_index(INDEX, table_name="templates")
    op.drop_column("templates", "display_name")
