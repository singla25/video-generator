"""Template endpoints: upload, consent, analysis, slot (AC1, AC5, AC6, AC18)."""

from __future__ import annotations

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse, Response

from vidgen.api.deps import container, require_csrf
from vidgen.api.errors import NOT_FOUND, VALIDATION_ERROR, ApiError
from vidgen.api.schemas import DisplayNameBody, SlotRequest, candidates_json, template_json
from vidgen.api.uploads import PAYLOAD_TOO_LARGE, UploadTooLargeError, read_upload
from vidgen.api.video_response import video_response
from vidgen.domain.codes import FailureCode

router = APIRouter(prefix="/templates", tags=["templates"], dependencies=[Depends(require_csrf)])
_TICKED = frozenset({"true", "1", "on", "yes"})
MAX_QUERY_CHARS = 200


def _too_large(code: FailureCode, message: str) -> ApiError:
    """413 that says the file is too large."""
    return ApiError(PAYLOAD_TOO_LARGE, code.value, message)


@router.post("", status_code=201)
async def upload_template(request: Request) -> dict[str, Any]:
    """Upload a template video and the word to replace (``original_name``)."""
    app = container(request)
    try:
        async with read_upload(request, max_file_bytes=app.settings.max_video_bytes) as form:
            video = form.files.get("video")
            if video is None:
                raise ApiError(422, VALIDATION_ERROR)
            created = await run_in_threadpool(
                app.templates.upload_template,
                video,
                form.fields.get("original_name", ""),
                form.fields.get("display_name"),
            )
    except UploadTooLargeError:
        raise _too_large(FailureCode.UNSUPPORTED_VIDEO, "The video file is too large.") from None
    return template_json(created)


@router.get("")
def list_templates(request: Request) -> dict[str, Any]:
    """All templates."""
    return {"templates": [template_json(t) for t in container(request).templates.list_templates()]}


@router.get("/display-name")
def check_display_name(
    request: Request,
    name: Annotated[str, Query(max_length=MAX_QUERY_CHARS)],
    template_id: UUID | None = None,
) -> dict[str, Any]:
    """Whether a dropdown name is free, with free variations if it is not."""
    found = container(request).templates.check_display_name(name, template_id)
    return {"available": found.available, "suggestions": found.suggestions}


@router.put("/{template_id}/display-name")
def rename_template(template_id: UUID, body: DisplayNameBody, request: Request) -> dict[str, Any]:
    """Change the name shown in the dropdown."""
    return template_json(container(request).templates.rename(template_id, body.display_name))


@router.get("/{template_id}")
def get_template(template_id: UUID, request: Request) -> dict[str, Any]:
    """One template with its profile."""
    return template_json(container(request).templates.get(template_id))


@router.delete("/{template_id}", status_code=204)
def delete_template(template_id: UUID, request: Request) -> Response:
    """Delete the template, its consent records and files; refused while a batch uses it."""
    container(request).templates.delete(template_id)
    return Response(status_code=204)


@router.get("/{template_id}/video")
def template_video(
    template_id: UUID,
    request: Request,
    range_header: Annotated[str | None, Header(alias="Range")] = None,
) -> Response:
    """The template video (for the slot editor); byte ranges are supported."""
    app = container(request)
    key = app.templates.get(template_id).video_key
    try:
        stream = app.storage.open(key)
    except FileNotFoundError:
        raise ApiError(404, NOT_FOUND) from None
    return video_response(stream, range_header)


@router.post("/{template_id}/consent")
async def upload_consent(template_id: UUID, request: Request) -> JSONResponse:
    """Upload the consent file together with the confirmation tick (C1)."""
    app = container(request)
    try:
        async with read_upload(request, max_file_bytes=app.settings.max_consent_bytes) as form:
            ticked = form.fields.get("confirmed", "").strip().lower() in _TICKED
            template = await run_in_threadpool(
                app.templates.attach_consent, template_id, form.files.get("file"), ticked
            )
    except UploadTooLargeError:
        raise _too_large(
            FailureCode.CONSENT_FILE_INVALID, "The consent file is too large."
        ) from None
    return JSONResponse(template_json(template))


@router.post("/{template_id}/analyse")
def analyse(template_id: UUID, request: Request, force: bool = False) -> dict[str, Any]:
    """Find the slot with speech-to-text (a stored result is reused unless ``force``)."""
    template, candidates = container(request).templates.analyse_with_candidates(
        template_id, force=force
    )
    return {**template_json(template), "candidates": candidates_json(candidates)}


@router.put("/{template_id}/slot")
def set_slot(template_id: UUID, body: SlotRequest, request: Request) -> dict[str, Any]:
    """Set the slot and any extra name slots manually; they must be confirmed again."""
    return template_json(
        container(request).templates.set_slot(
            template_id, body.start_s, body.end_s, tuple(body.extra_slots)
        )
    )


@router.post("/{template_id}/slot/confirm")
def confirm_slot(template_id: UUID, request: Request) -> dict[str, Any]:
    """Confirm the current slot."""
    return template_json(container(request).templates.confirm_slot(template_id))
