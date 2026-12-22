"""A user gives a batch its own name; output folders are not touched."""

from __future__ import annotations

from dataclasses import replace
from uuid import UUID

from vidgen.domain.display_names import MAX_BATCH_TITLE_CHARS, clean_name, usable_name
from vidgen.services.batch_support import BatchContext, audit, load_batch
from vidgen.services.errors import InvalidInputError


def rename_batch(ctx: BatchContext, batch_id: UUID, raw: str) -> None:
    """Store the cleaned title; an empty one removes it."""
    title = clean_name(raw)
    if title and not usable_name(title, MAX_BATCH_TITLE_CHARS):
        raise InvalidInputError("title is too long or has control characters")
    with ctx.uow() as uow:
        batch = load_batch(uow, batch_id, lock=True)
        uow.batches.save(replace(batch, title=title or None))
        audit(ctx, uow, "BATCH_RENAMED", batch_id=str(batch_id))
        uow.commit()
