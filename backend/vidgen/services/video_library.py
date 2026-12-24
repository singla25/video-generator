"""The video library: list, watch, move to Deleted, restore, and remove for good.

Names and IDs are personal data: audit entries hold ids only.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import BinaryIO
from uuid import UUID

from vidgen.domain.naming import output_file_name
from vidgen.ports import UnitOfWork
from vidgen.ports.videos import VideoRecord
from vidgen.services.audit import ACTOR_SYSTEM
from vidgen.services.batch_rules import page_count
from vidgen.services.batch_support import BatchContext, audit
from vidgen.services.errors import StateConflictError, VideoNotFoundError
from vidgen.services.storage_cleanup import delete_stored
from vidgen.services.unused_templates import drop_unused_template


@dataclass(frozen=True)
class VideoPage:
    """One page of one list."""

    videos: list[VideoRecord]
    page: int
    total: int
    total_pages: int
    retention_days: int

    def purge_at(self, video: VideoRecord) -> datetime | None:
        """When a deleted video is removed for good."""
        if video.deleted_at is None:
            return None
        return video.deleted_at + timedelta(days=self.retention_days)


class VideoLibrary:
    """Everything that can be done with finished videos."""

    def __init__(self, ctx: BatchContext) -> None:
        self._ctx = ctx

    def page(self, *, deleted: bool, page: int, page_size: int) -> VideoPage:
        """Current or deleted videos, newest first."""
        with self._ctx.uow() as uow:
            videos, total = uow.batches.videos_page(
                deleted=deleted, offset=(page - 1) * page_size, limit=page_size
            )
        pages = page_count(total, page_size)
        return VideoPage(videos, page, total, pages, self._ctx.retention_days)

    def open(self, video_id: UUID) -> tuple[str, BinaryIO]:
        """(file name, open stream) of a video in either list."""
        with self._ctx.uow() as uow:
            video = self._load(uow, video_id)
        try:
            return output_file_name(video.voter_id), self._ctx.storage.open(video.output_key)
        except FileNotFoundError:
            raise VideoNotFoundError from None

    def delete(self, video_id: UUID) -> None:
        """Move a current video to Deleted; its file is kept."""
        self._move(video_id, to_deleted=True)

    def restore(self, video_id: UUID) -> None:
        """Move a deleted video back to the current list."""
        self._move(video_id, to_deleted=False)

    def purge(self, cutoff: datetime) -> int:
        """Remove for good every video that went to Deleted before ``cutoff``."""
        with self._ctx.uow() as uow:
            expired = uow.batches.expired_videos(cutoff)
        return sum(self._purge_one(video_id, cutoff) for video_id in expired)

    def _move(self, video_id: UUID, *, to_deleted: bool) -> None:
        ctx = self._ctx
        with ctx.uow() as uow:
            video = self._locked(uow, video_id)
            if (video.deleted_at is None) is not to_deleted:
                raise StateConflictError(StateConflictError.INVALID_STATE)
            uow.batches.set_video_deleted(video_id, ctx.clock.now() if to_deleted else None)
            event = "VIDEO_DELETED" if to_deleted else "VIDEO_RESTORED"
            audit(ctx, uow, event, batch_id=str(video.batch_id), row_number=video.row_number)
            uow.commit()

    def _purge_one(self, video_id: UUID, cutoff: datetime) -> bool:
        ctx = self._ctx
        with ctx.uow() as uow:
            try:
                video = self._locked(uow, video_id)
            except VideoNotFoundError:
                return False
            if video.deleted_at is None or video.deleted_at >= cutoff:
                return False  # restored in the meantime
            uow.batches.forget_video_file(video_id)
            keys = [video.output_key]
            batch_id = video.batch_id
            if uow.batches.is_hidden(batch_id) and not uow.batches.has_videos(batch_id):
                template_id = uow.batches.template_of(batch_id)
                uow.batches.delete(batch_id)  # nothing left to keep it for
                if template_id is not None:
                    keys += drop_unused_template(uow, template_id)
            audit(
                ctx,
                uow,
                "VIDEO_PURGED",
                actor=ACTOR_SYSTEM,
                batch_id=str(batch_id),
                row_number=video.row_number,
            )
            uow.commit()
        delete_stored(ctx.storage, keys)
        return True

    def _locked(self, uow: UnitOfWork, video_id: UUID) -> VideoRecord:
        """The video read again under its batch's row lock."""
        uow.batches.lock_batch(self._load(uow, video_id).batch_id)
        return self._load(uow, video_id)

    @staticmethod
    def _load(uow: UnitOfWork, video_id: UUID) -> VideoRecord:
        video = uow.batches.find_video(video_id)
        if video is None:
            raise VideoNotFoundError
        return video
