"""Endpoints to listen to the names of a batch before its videos are made."""

from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import Response

from vidgen.api.deps import container, require_csrf
from vidgen.api.schemas_batches import MAX_VOICE_ROWS, VoicesBody
from vidgen.api.video_response import video_response
from vidgen.services.voice_preview import RowVoice

router = APIRouter(prefix="/batches", tags=["voices"], dependencies=[Depends(require_csrf)])
AUDIO_TYPE = "audio/wav"


def _voices_json(voices: list[RowVoice]) -> dict[str, Any]:
    return {"voices": [{"row_number": v.row_number, "ready": v.ready} for v in voices]}


@router.post("/{batch_id}/voices", status_code=202)
def request_voices(batch_id: UUID, body: VoicesBody, request: Request) -> dict[str, Any]:
    """Have the names of these rows spoken by the worker."""
    service = container(request).batches
    return _voices_json(service.request_voices(batch_id, body.row_numbers, again=body.again))


@router.get("/{batch_id}/voices")
def get_voices(
    batch_id: UUID,
    request: Request,
    row: Annotated[list[int], Query(min_length=1, max_length=MAX_VOICE_ROWS)],
) -> dict[str, Any]:
    """Which of these rows can be heard now."""
    return _voices_json(container(request).batches.voices(batch_id, row))


@router.get("/{batch_id}/rows/{row_number}/voice")
def play_voice(
    batch_id: UUID,
    row_number: int,
    request: Request,
    range_header: Annotated[str | None, Header(alias="Range")] = None,
) -> Response:
    """The spoken name; never cached, because it can be spoken again."""
    stream = container(request).batches.voice(batch_id, row_number)
    headers = {"Cache-Control": "no-store"}
    return video_response(stream, range_header, media_type=AUDIO_TYPE, headers=headers)
