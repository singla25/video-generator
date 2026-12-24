"""``SqlBatchStore`` methods for the video library and for deleted batches."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import UUID

from sqlalchemy import ColumnElement, exists, func, select, update
from sqlalchemy.orm import Session

from vidgen.ports.videos import VideoRecord

from .models import Batch, BatchRow

if TYPE_CHECKING:
    from vidgen.infrastructure.crypto.aesgcm import AesGcmCipher

# A row holds a video exactly while these are true.
IS_VIDEO = (BatchRow.status == "COMPLETED", BatchRow.output_key.is_not(None))


def batch_has_videos() -> ColumnElement[bool]:
    """Condition on ``Batch``: at least one of its rows still holds a video."""
    return exists().where(BatchRow.batch_id == Batch.id, *IS_VIDEO)


class VideoMixin:
    """The video library on Postgres."""

    _session: Session
    _cipher: AesGcmCipher

    def videos_page(
        self, *, deleted: bool, offset: int, limit: int
    ) -> tuple[list[VideoRecord], int]:
        """Newest-first page of one list and its total."""
        when = BatchRow.video_deleted_at
        conditions = (*IS_VIDEO, when.is_not(None) if deleted else when.is_(None))
        newest = when if deleted else BatchRow.finished_at
        query = (
            self._videos()
            .where(*conditions)
            .order_by(newest.desc().nulls_last(), Batch.created_at.desc(), BatchRow.row_number)
            .offset(offset)
            .limit(limit)
        )
        total = self._session.execute(
            select(func.count()).select_from(BatchRow).where(*conditions)
        ).scalar_one()
        return [self._video(*found) for found in self._session.execute(query)], int(total)

    def find_video(self, video_id: UUID) -> VideoRecord | None:
        """A video by its row id."""
        query = self._videos().where(BatchRow.id == video_id, *IS_VIDEO)
        found = self._session.execute(query).first()
        return None if found is None else self._video(*found)

    def lock_batch(self, batch_id: UUID) -> None:
        """Row lock on the batch, deleted or not."""
        self._session.execute(select(Batch.id).where(Batch.id == batch_id).with_for_update())

    def set_video_deleted(self, video_id: UUID, at: datetime | None) -> None:
        """Move one video between the lists."""
        self._session.execute(
            update(BatchRow).where(BatchRow.id == video_id).values(video_deleted_at=at)
        )

    def delete_batch_videos(self, batch_id: UUID, at: datetime) -> None:
        """Move the batch's current videos to Deleted; earlier ones keep their date."""
        self._session.execute(
            update(BatchRow)
            .where(BatchRow.batch_id == batch_id, *IS_VIDEO, BatchRow.video_deleted_at.is_(None))
            .values(video_deleted_at=at)
        )

    def has_videos(self, batch_id: UUID) -> bool:
        """True while the batch holds any video."""
        query = select(BatchRow.id).where(BatchRow.batch_id == batch_id, *IS_VIDEO).limit(1)
        return self._session.execute(query).first() is not None

    def expired_videos(self, cutoff: datetime) -> list[UUID]:
        """Videos in Deleted since before ``cutoff``."""
        query = select(BatchRow.id).where(*IS_VIDEO, BatchRow.video_deleted_at < cutoff)
        return list(self._session.scalars(query))

    def forget_video_file(self, video_id: UUID) -> None:
        """Drop the storage key; ``video_deleted_at`` stays as the record of why."""
        self._session.execute(
            update(BatchRow).where(BatchRow.id == video_id).values(output_key=None)
        )

    def hide(self, batch_id: UUID, at: datetime) -> None:
        """Mark the batch deleted."""
        self._session.execute(update(Batch).where(Batch.id == batch_id).values(deleted_at=at))

    def is_hidden(self, batch_id: UUID) -> bool:
        """True for a deleted batch."""
        query = select(Batch.id).where(Batch.id == batch_id, Batch.deleted_at.is_not(None))
        return self._session.execute(query).first() is not None

    def template_of(self, batch_id: UUID) -> UUID | None:
        """The batch's template id."""
        query = select(Batch.template_id).where(Batch.id == batch_id)
        return self._session.execute(query).scalar_one_or_none()

    @staticmethod
    def _videos() -> Any:
        return select(BatchRow, Batch.title, Batch.folder_name, Batch.deleted_at).join(
            Batch, Batch.id == BatchRow.batch_id
        )

    def _video(
        self, row: BatchRow, title: str | None, folder: str | None, hidden_at: datetime | None
    ) -> VideoRecord:
        assert row.output_key is not None  # noqa: S101 - every query filters on it
        return VideoRecord(
            id=row.id,
            batch_id=row.batch_id,
            batch_name=title or folder,
            batch_available=hidden_at is None,
            row_number=row.row_number,
            name=self._cipher.decrypt(bytes(row.name_enc)),
            voter_id=self._cipher.decrypt(bytes(row.voter_id_enc)),
            output_key=row.output_key,
            created_at=row.finished_at,
            deleted_at=row.video_deleted_at,
        )
