"""The video library: every finished video, whatever happened to its batch or template.

Pure data and Protocols: no I/O and no framework imports.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True)
class VideoRecord:
    """One finished video with the personal data decrypted (admin responses only, B6)."""

    id: UUID  # the row's id
    batch_id: UUID
    batch_name: str | None
    batch_available: bool  # False once the batch was deleted
    row_number: int
    name: str
    voter_id: str
    output_key: str
    created_at: datetime | None
    deleted_at: datetime | None  # set while the video is in Deleted


class VideoStore(Protocol):
    """Persistence of the library. Mutating methods run in the caller's transaction."""

    def videos_page(
        self, *, deleted: bool, offset: int, limit: int
    ) -> tuple[list[VideoRecord], int]:
        """Newest-first page of current or deleted videos and that list's total."""
        ...

    def find_video(self, video_id: UUID) -> VideoRecord | None:
        """A video whose file still exists, in either list."""
        ...

    def lock_batch(self, batch_id: UUID) -> None:
        """Take the batch's row lock, also when the batch was deleted."""
        ...

    def set_video_deleted(self, video_id: UUID, at: datetime | None) -> None:
        """Move a video to Deleted (``at``) or back to current (None)."""
        ...

    def delete_batch_videos(self, batch_id: UUID, at: datetime) -> None:
        """Move every current video of the batch to Deleted."""
        ...

    def has_videos(self, batch_id: UUID) -> bool:
        """True while any video file of the batch is kept, in either list."""
        ...

    def expired_videos(self, cutoff: datetime) -> list[UUID]:
        """Videos that went to Deleted before ``cutoff``."""
        ...

    def forget_video_file(self, video_id: UUID) -> None:
        """Record that the video's file is gone for good."""
        ...

    def hide(self, batch_id: UUID, at: datetime) -> None:
        """Delete a batch that still has videos: it disappears, its videos' rows stay."""
        ...

    def is_hidden(self, batch_id: UUID) -> bool:
        """True for a deleted batch that is only kept for its videos."""
        ...

    def template_of(self, batch_id: UUID) -> UUID | None:
        """The batch's template, also when the batch was deleted."""
        ...
