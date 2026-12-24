"""Batch data types and the ports used by the batch services (T12).

Pure data and Protocols: no I/O and no framework imports.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Literal, Protocol
from uuid import UUID

from vidgen.domain.providers import MeasuredRun
from vidgen.domain.status import ApprovalFingerprint, BatchListView
from vidgen.ports.row_edits import RowEditStore
from vidgen.ports.videos import VideoStore

PREVIEW_NONE = "NONE"
PREVIEW_PENDING = "PENDING"
PREVIEW_READY = "READY"
PREVIEW_FAILED = "FAILED"


@dataclass(frozen=True)
class MappingRecord:
    """Which sheet columns hold the name, the ID and the optional spoken name."""

    name_column: str
    id_column: str
    spoken_name_column: str | None
    name_index: int
    id_index: int
    spoken_name_index: int | None

    @property
    def indexes(self) -> tuple[int | None, ...]:
        """Column indexes in a fixed order, used in the approval fingerprint."""
        return (self.name_index, self.id_index, self.spoken_name_index)


@dataclass(frozen=True)
class PreviewRecord:
    """State of the preview render and of its approval (AC7, A5)."""

    status: str = PREVIEW_NONE
    key: str | None = None
    row_id: UUID | None = None
    failure_code: str | None = None
    requested_for: ApprovalFingerprint | None = None
    rendered_for: ApprovalFingerprint | None = None
    approved_for: ApprovalFingerprint | None = None
    spoken_name: str | None = None  # human-confirmed spelling; plaintext here, encrypted at rest


@dataclass
class BatchRecord:
    """A batch as the services see it."""

    id: UUID
    template_id: UUID
    status: str
    created_at: datetime
    sheet_key: str | None = None
    sheet_name: str | None = None
    folder_name: str | None = None
    idempotency_key: str | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    mapping: MappingRecord | None = None
    preview: PreviewRecord = field(default_factory=PreviewRecord)
    provider_id: str | None = None  # chosen render provider; None = the default provider
    data_class: str = "real"  # "real" or "demo" (C5), declared at upload
    lipsync_quality: str = "standard"  # LipSyncQuality, chosen at upload
    title: str | None = None  # the user's own name for the batch
    paused_at: datetime | None = None  # None while paused: the retention job starts the clock


@dataclass(frozen=True)
class NewBatchRow:
    """A row to store; name and ID are plaintext here and encrypted by the store."""

    row_number: int
    name: str
    voter_id: str
    spoken_name: str | None
    status: str
    failure_code: str | None = None


@dataclass(frozen=True)
class RowView:
    """A stored row with its personal data decrypted (admin responses only, B6)."""

    id: UUID
    row_number: int
    status: str
    name: str
    voter_id: str
    spoken_name: str | None
    failure_code: str | None
    render_seconds: float | None
    output_key: str | None
    video_deleted: bool = False  # its video is in Deleted, or was removed for good


@dataclass(frozen=True)
class DayStat:
    """Completed videos on one UTC day."""

    videos: int
    avg_render_seconds: float | None


@dataclass(frozen=True)
class StuckRow:
    """A row that may have lost its queue message; ids only, no personal data."""

    batch_id: UUID
    row_id: UUID
    kind: Literal["row", "preview"]
    provider_id: str | None = None  # the batch's provider; None = default provider


class BatchStore(RowEditStore, VideoStore, Protocol):
    """Persistence for batches and rows. Mutating methods run in the caller's transaction."""

    def add(self, campaign_id: UUID, batch: BatchRecord) -> None:
        """Insert a new batch."""
        ...

    def get(self, batch_id: UUID, *, lock: bool = False) -> BatchRecord | None:
        """Return a batch; ``lock`` takes a row lock for the rest of the transaction."""
        ...

    def save(self, batch: BatchRecord) -> None:
        """Write the batch's changes."""
        ...

    def delete(self, batch_id: UUID) -> None:
        """Delete a batch; the database removes its rows."""
        ...

    def list_page(
        self, offset: int, limit: int, view: BatchListView = BatchListView.ALL
    ) -> tuple[list[BatchRecord], int]:
        """Newest-first page of the batches in ``view`` and the total count of that view."""
        ...

    def by_idempotency_key(self, key: str) -> UUID | None:
        """Id of the batch that used this start key, if any."""
        ...

    def folders_in_use(self) -> set[str]:
        """Output folder names already given to batches."""
        ...

    def expired(self, cutoff: datetime) -> list[UUID]:
        """Batches the retention job must delete (A8, B12)."""
        ...

    def paused_ids(self) -> list[UUID]:
        """Every paused batch, for the retention job."""
        ...

    def replace_rows(self, campaign_id: UUID, batch_id: UUID, rows: Iterable[NewBatchRow]) -> None:
        """Delete the batch's rows and store ``rows`` (streamed, written in chunks)."""
        ...

    def counts(self, batch_ids: list[UUID]) -> dict[UUID, dict[str, int]]:
        """Row counts by status for each batch."""
        ...

    def first_live_row_id(self, batch_id: UUID) -> UUID | None:
        """The first row that is not SKIPPED (the preview row)."""
        ...

    def queued_row_ids(self, batch_id: UUID) -> list[UUID]:
        """Ids of QUEUED rows in sheet order."""
        ...

    def skip_unselected(self, batch_id: UUID, limit: int) -> int:
        """Mark QUEUED rows after the first ``limit`` (sheet order) SKIPPED as NOT_SELECTED.

        Returns how many rows were skipped.
        """
        ...

    def cancel_queued(self, batch_id: UUID, finished_at: datetime) -> int:
        """Turn QUEUED rows into CANCELLED; returns how many."""
        ...

    def requeue_failed(self, batch_id: UUID) -> list[UUID]:
        """Turn FAILED rows into QUEUED (clearing the failure code); returns their ids."""
        ...

    def set_row_spelling(self, batch_id: UUID, row_number: int, spoken: str) -> bool:
        """Store a spelling on a QUEUED row; False if the row is in another state."""
        ...

    def requeue_row(self, batch_id: UUID, row_number: int) -> UUID | None:
        """Turn one FAILED row into QUEUED atomically; its id, or None if it was not FAILED."""
        ...

    def get_row(self, batch_id: UUID, row_number: int) -> RowView | None:
        """One row by sheet row number."""
        ...

    def get_row_by_id(self, batch_id: UUID, row_id: UUID) -> RowView | None:
        """One row by its id (the preview row)."""
        ...

    def rows_page(
        self,
        batch_id: UUID,
        status: str | None,
        offset: int,
        limit: int,
        failure_code: str | None = None,
    ) -> tuple[list[RowView], int]:
        """A page of rows in sheet order plus the number of matching rows."""
        ...

    def iter_rows(
        self, batch_id: UUID, statuses: list[str] | None = None, failure_code: str | None = None
    ) -> Iterator[RowView]:
        """All (optionally filtered) rows in sheet order, fetched in chunks."""
        ...

    def failure_breakdown(self, batch_id: UUID) -> list[tuple[str, int]]:
        """(code, count) of FAILED rows, biggest group first."""
        ...

    def recent_render_seconds(self, batch_id: UUID, limit: int) -> list[float]:
        """Render times of the last completed rows, oldest first."""
        ...

    def daily_stats(self, first_day: date, last_day: date) -> dict[date, DayStat]:
        """Completed rows per UTC day, previews excluded."""
        ...

    def stuck_candidates(self, cutoff: datetime, after: UUID | None, limit: int) -> list[StuckRow]:
        """QUEUED rows of RUNNING batches started before ``cutoff`` and pending DRAFT previews.

        Ordered by row id; ``after`` is the last row id of the previous page.
        """
        ...

    def output_keys(self, batch_id: UUID) -> list[str]:
        """Storage keys of every rendered output file."""
        ...

    def batch_spent(self, batch_id: UUID) -> float:
        """Measured cost (USD) of this batch's rows."""
        ...

    def provider_spent(self, provider_id: str, include_unrouted: bool) -> float:
        """Measured cost of every row the provider rendered; unrouted batches if asked."""
        ...

    def provider_runs(
        self, provider_id: str, include_unrouted: bool, lipsync_quality: str, limit: int
    ) -> list[MeasuredRun]:
        """The latest completed rows the provider rendered with that lip sync (time only)."""
        ...


class JobQueue(Protocol):
    """Hands render work to the workers. The API never renders (CLAUDE.md section 4)."""

    def enqueue_preview(self, batch_id: UUID, row_id: UUID, queue_name: str | None = None) -> None:
        """Queue the preview render of one row (``queue_name`` None = the default queue)."""
        ...

    def enqueue_rows(
        self, batch_id: UUID, row_ids: list[UUID], queue_name: str | None = None
    ) -> None:
        """Queue one render job per row on ``queue_name`` (None = the default queue)."""
        ...

    def enqueue_spellings(self, batch_id: UUID) -> None:
        """Queue one job that suggests the spoken spelling of the batch's rows."""
        ...

    def enqueue_voices(self, batch_id: UUID, row_ids: list[UUID]) -> None:
        """Queue one job that speaks these rows' names, so a person can listen to them."""
        ...

    def depth(self, queue_name: str | None = None) -> int:
        """Messages waiting in the queue (None = the default queue)."""
        ...

    def has_live_job(self, row_id: UUID) -> bool:
        """True while a message for this row is queued or running."""
        ...
