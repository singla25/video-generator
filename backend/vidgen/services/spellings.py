"""A human corrects the spoken spelling of one waiting row (BL-13).

Names and spellings are personal data: the audit entry holds the row number only.
"""

from __future__ import annotations

from dataclasses import replace
from uuid import UUID

from vidgen.domain.status import BatchState
from vidgen.domain.validation import RowRules, spoken_name_ok
from vidgen.ports.batches import RowView
from vidgen.services.batch_support import BatchContext, audit, load_batch
from vidgen.services.errors import BatchNotFoundError, InvalidInputError, StateConflictError

EDITABLE = frozenset({BatchState.DRAFT.value, BatchState.PAUSED.value})


def set_row_spelling(ctx: BatchContext, batch_id: UUID, row_number: int, spoken: str) -> RowView:
    """Store the spelling of a waiting row of a draft or paused batch."""
    spoken = spoken.strip()
    if not spoken_name_ok(spoken, RowRules(ctx.max_name_graphemes)):
        raise InvalidInputError("spoken_name has unusable characters or is too long")
    with ctx.uow() as uow:
        batch = load_batch(uow, batch_id, lock=True)
        if batch.status not in EDITABLE:
            raise StateConflictError(StateConflictError.INVALID_STATE)
        row = uow.batches.get_row(batch_id, row_number)
        if row is None:
            raise BatchNotFoundError
        if row.id == batch.preview.row_id:
            # That row is rendered with the spelling confirmed in the preview.
            raise StateConflictError(StateConflictError.PREVIEW_ROW_SPELLING)
        if not uow.batches.set_row_spelling(batch_id, row_number, spoken):
            raise StateConflictError(StateConflictError.INVALID_STATE)
        audit(ctx, uow, "ROW_SPELLING_SET", batch_id=str(batch_id), row_number=row_number)
        uow.commit()
    return replace(row, spoken_name=spoken)
