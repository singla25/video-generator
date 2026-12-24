"""Video library endpoints: list, watch, move to Deleted, restore."""

from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.responses import Response

from vidgen.api.deps import container, require_csrf
from vidgen.api.downloads import attachment_header
from vidgen.api.video_response import video_response
from vidgen.ports.videos import VideoRecord
from vidgen.services.video_library import VideoPage

router = APIRouter(prefix="/videos", tags=["videos"], dependencies=[Depends(require_csrf)])
DEFAULT_PAGE_SIZE = 24
MAX_PAGE_SIZE = 200


def _time(value: datetime | None) -> str | None:
    return None if value is None else value.isoformat()


def _video_json(video: VideoRecord, page: VideoPage) -> dict[str, Any]:
    return {
        "id": str(video.id),
        "batch_id": str(video.batch_id),
        "batch_name": video.batch_name,
        "batch_available": video.batch_available,
        "row_number": video.row_number,
        "name": video.name,
        "voter_id": video.voter_id,
        "created_at": _time(video.created_at),
        "deleted_at": _time(video.deleted_at),
        "purge_at": _time(page.purge_at(video)),
    }


@router.get("")
def list_videos(
    request: Request,
    view: Literal["current", "deleted"] = "current",
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=MAX_PAGE_SIZE)] = DEFAULT_PAGE_SIZE,
) -> dict[str, Any]:
    """Current or deleted videos, newest first."""
    found = container(request).videos.page(
        deleted=view == "deleted", page=page, page_size=page_size
    )
    return {
        "videos": [_video_json(v, found) for v in found.videos],
        "page": found.page,
        "total": found.total,
        "total_pages": found.total_pages,
        "retention_days": found.retention_days,
    }


@router.get("/{video_id}/file")
def video_file(
    video_id: UUID,
    request: Request,
    range_header: Annotated[str | None, Header(alias="Range")] = None,
) -> Response:
    """The video itself; byte ranges are supported."""
    name, stream = container(request).videos.open(video_id)
    headers = {"Content-Disposition": attachment_header(name)}
    return video_response(stream, range_header, headers=headers)


@router.delete("/{video_id}", status_code=204)
def delete_video(video_id: UUID, request: Request) -> Response:
    """Move the video to Deleted."""
    container(request).videos.delete(video_id)
    return Response(status_code=204)


@router.post("/{video_id}/restore", status_code=204)
def restore_video(video_id: UUID, request: Request) -> Response:
    """Move the video back."""
    container(request).videos.restore(video_id)
    return Response(status_code=204)
