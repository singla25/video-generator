"""Corrections to an existing batch: its own name and single rows."""

from __future__ import annotations

from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, Request

from vidgen.api.deps import container, require_csrf
from vidgen.api.schemas_batches import RowEditBody, TitleBody, batch_json, row_json
from vidgen.services.row_edit import RowEdit

router = APIRouter(prefix="/batches", tags=["batches"], dependencies=[Depends(require_csrf)])


@router.patch("/{batch_id}")
def rename_batch(batch_id: UUID, body: TitleBody, request: Request) -> dict[str, Any]:
    """Give the batch its own name (empty removes it)."""
    return batch_json(container(request).batches.rename(batch_id, body.title))


@router.put("/{batch_id}/rows/{row_number}")
def edit_row(
    batch_id: UUID, row_number: int, body: RowEditBody, request: Request
) -> dict[str, Any]:
    """Correct a row's name, ID or spoken name; a made video is made again."""
    edit = RowEdit(body.name, body.voter_id, body.spoken_name)
    return row_json(container(request).batches.edit_row(batch_id, row_number, edit))
