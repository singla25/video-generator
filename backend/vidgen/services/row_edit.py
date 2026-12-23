"""A user corrects a row's name, ID or spoken name; a video already made is made again.

Names, IDs and spellings are personal data: the audit entry holds the row number only.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from uuid import UUID

from vidgen.domain.codes import DomainError, FailureCode
from vidgen.domain.status import BatchAction, BatchState
from vidgen.domain.validation import RowInput, RowRules, RowValidator, plain_apostrophes
from vidgen.ports.batches import BatchRecord, PreviewRecord, RowView
from vidgen.ports.row_edits import RowChange
from vidgen.services.batch_support import (
    BatchContext,
    audit,
    enqueue_rows,
    load_batch,
    queue_spellings,
    reopened,
    require_previewed_template,
    transition,
)
from vidgen.services.errors import BatchNotFoundError, StateConflictError
from vidgen.services.storage_cleanup import delete_stored

EDITABLE = frozenset({BatchState.DRAFT.value, BatchState.PAUSED.value, BatchState.COMPLETED.value})
NOT_SELECTED = FailureCode.NOT_SELECTED.value


@dataclass(frozen=True)
class RowEdit:
    """The values the user wants the row to have."""

    name: str
    voter_id: str
    spoken_name: str | None


def edit_row(ctx: BatchContext, batch_id: UUID, row_number: int, edit: RowEdit) -> RowView:
    """Change one row of a batch that is not running."""
    wanted = RowEdit(
        plain_apostrophes(edit.name.strip()),
        edit.voter_id.strip(),
        plain_apostrophes((edit.spoken_name or "").strip()) or None,
    )
    _validate(ctx, row_number, wanted)
    with ctx.uow() as uow:
        batch = load_batch(uow, batch_id, lock=True)
        if batch.status not in EDITABLE:
            raise StateConflictError(StateConflictError.INVALID_STATE)
        row = uow.batches.get_row(batch_id, row_number)
        if row is None:
            raise BatchNotFoundError
        if _unchanged(batch, row, wanted):
            return row
        if row.status == "PROCESSING":
            raise StateConflictError(StateConflictError.ROW_BUSY)
        if uow.batches.voter_id_taken(batch_id, wanted.voter_id, row_number):
            raise StateConflictError(StateConflictError.ROW_ID_TAKEN)
        change = _change_for(ctx, batch, row, wanted)
        remake = batch.status == BatchState.COMPLETED.value and change.status == "QUEUED"
        if remake:
            state = transition(batch, BatchAction.RETRY)
            require_previewed_template(uow, batch)
            batch = reopened(batch, state)
        stale = [row.output_key] if row.output_key else []
        batch, preview_file = _forget_preview(batch, row)
        stale += preview_file
        if not uow.batches.update_row(batch_id, row_number, change):
            raise StateConflictError(StateConflictError.ROW_BUSY)
        uow.batches.save(batch)
        audit(ctx, uow, "ROW_EDITED", batch_id=str(batch_id), row_number=row_number)
        uow.commit()
        saved = uow.batches.get_row(batch_id, row_number)
    assert saved is not None  # noqa: S101 - updated under the batch lock just above
    delete_stored(ctx.storage, stale)  # before queueing: the new video may reuse the key
    if remake:
        enqueue_rows(ctx, batch, [saved.id])
    elif change.spoken_name is None:
        queue_spellings(ctx, batch_id)
    return saved


def _validate(ctx: BatchContext, row_number: int, edit: RowEdit) -> None:
    """The same checks a row from the sheet must pass."""
    verdict = RowValidator(RowRules(ctx.max_name_graphemes)).validate(
        RowInput(row_number, edit.name, edit.voter_id, edit.spoken_name)
    )
    if verdict.code is not None:
        raise DomainError(verdict.code)


def _unchanged(batch: BatchRecord, row: RowView, edit: RowEdit) -> bool:
    """True if saving would change nothing, so an existing video must be kept."""
    spoken = row.spoken_name
    if row.id == batch.preview.row_id and batch.preview.spoken_name:
        spoken = batch.preview.spoken_name
    return (row.name, row.voter_id, spoken) == (edit.name, edit.voter_id, edit.spoken_name)


def _change_for(ctx: BatchContext, batch: BatchRecord, row: RowView, edit: RowEdit) -> RowChange:
    """The row's new content and status."""
    spoken = edit.spoken_name
    if spoken is None and ctx.require_spelling and ctx.transliterator is not None:
        spoken = ctx.transliterator.transliterate(edit.name, ctx.spoken_script) or None
    # A row left out by the video limit stays left out: editing must not add videos.
    left_out = row.status == "SKIPPED" and row.failure_code == NOT_SELECTED
    return RowChange(
        name=edit.name,
        voter_id=edit.voter_id,
        spoken_name=spoken,
        status=row.status if left_out else "QUEUED",
        failure_code=row.failure_code if left_out else None,
    )


def _forget_preview(batch: BatchRecord, row: RowView) -> tuple[BatchRecord, list[str]]:
    """Drop what the preview knows about an edited preview row.

    A draft needs a new preview. A started batch keeps its approval (it covers the slot and the
    columns) but must not speak the old confirmed spelling.
    """
    preview = batch.preview
    if preview.row_id != row.id:
        return batch, []
    if batch.status == BatchState.DRAFT.value:
        stale = [preview.key] if preview.key else []
        return replace(batch, preview=PreviewRecord()), stale
    return replace(batch, preview=replace(preview, spoken_name=None)), []
