"""Lip sync quality per batch: batches.lipsync_quality.

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-23

Rules (D-14): additive only. Existing batches get "standard", which is how they were rendered.
"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Add the column."""
    op.add_column(
        "batches",
        sa.Column("lipsync_quality", sa.String(16), nullable=False, server_default="standard"),
    )


def downgrade() -> None:
    """Drop the column; nothing else changes."""
    op.drop_column("batches", "lipsync_quality")
