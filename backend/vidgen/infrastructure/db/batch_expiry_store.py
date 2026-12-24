"""``SqlBatchStore`` queries the retention job uses."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import Batch
from .video_store import batch_has_videos

FINISHED_STATUSES = ("COMPLETED", "CANCELLED")


class BatchExpiryMixin:
    """Which batches have outlived the retention period."""

    _session: Session

    def expired(self, cutoff: datetime) -> list[UUID]:
        """Batches past ``cutoff`` with nothing to keep: finished without videos, and drafts."""
        finished = Batch.status.in_(FINISHED_STATUSES) & (Batch.finished_at < cutoff)
        draft = (Batch.status == "DRAFT") & (Batch.created_at < cutoff)
        query = select(Batch.id).where(
            Batch.deleted_at.is_(None), (finished & ~batch_has_videos()) | draft
        )
        return list(self._session.scalars(query))

    def paused_ids(self) -> list[UUID]:
        """Every paused batch, for the retention job."""
        query = select(Batch.id).where(Batch.status == "PAUSED", Batch.deleted_at.is_(None))
        return list(self._session.scalars(query))
