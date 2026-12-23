"""System status for the dashboard banner: is the worker running, how many jobs wait."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, Request
from redis.exceptions import RedisError
from sqlalchemy.exc import SQLAlchemyError

from vidgen.api.deps import container, require_session
from vidgen.ports import JobQueue
from vidgen.services.schema_check import SchemaCheck
from vidgen.settings import Settings

logger = logging.getLogger(__name__)

BYTES_PER_MB = 1024 * 1024

router = APIRouter(prefix="/system", tags=["system"], dependencies=[Depends(require_session)])


def _queue_depth(queue: JobQueue) -> int | None:
    """Jobs waiting, or None when Redis cannot answer."""
    try:
        return queue.depth()
    except RedisError as exc:
        logger.warning("queue depth unavailable", extra={"error_type": type(exc).__name__})
        return None


def _schema_block(check: SchemaCheck | None) -> dict[str, Any] | None:
    """Schema state for the banner; None when there is no check or the database cannot answer."""
    if check is None:
        return None
    try:
        status = check.status()
    except SQLAlchemyError as exc:
        logger.warning("schema check unavailable", extra={"error_type": type(exc).__name__})
        return None
    return {
        "state": status.state.value,
        "current": status.current,
        "expected": status.expected,
        "message": status.message,
    }


def _spoken_suffix(raw: str) -> str:
    """The honorific the banner shows: surrounding spaces removed, "" when switched off.

    Stripped here as well as in the speech path so the banner shows exactly what is spoken.
    """
    return raw.strip()


def _limits(settings: Settings) -> dict[str, float]:
    """What an upload may hold and how long batches are kept, for the Settings page."""
    return {
        "min_video_seconds": settings.min_video_seconds,
        "max_video_seconds": settings.max_video_seconds,
        "max_video_mb": settings.max_video_bytes // BYTES_PER_MB,
        "max_sheet_rows": settings.max_sheet_rows,
        "max_name_characters": settings.max_name_graphemes,
        "retention_days": settings.retention_days,
    }


@router.get("/status")
def system_status(request: Request) -> dict[str, Any]:
    """Worker liveness, queue depth, Redis reachability and the schema state."""
    app = container(request)
    try:
        worker_alive, redis_ok = app.heartbeat.is_alive(), True
    except RedisError as exc:
        logger.warning("redis unreachable", extra={"error_type": type(exc).__name__})
        worker_alive, redis_ok = False, False
    depth = _queue_depth(app.queue)
    schema = _schema_block(app.schema)
    body: dict[str, Any] = {
        "worker_alive": worker_alive,
        "queue_depth": depth,
        "redis_ok": redis_ok,
        "ai_mode": app.settings.ai_mode,
        "spoken_suffix": _spoken_suffix(app.settings.spoken_suffix),
        "limits": _limits(app.settings),
    }
    if app.settings.lipsync_high_available:  # left out where only the standard one exists
        body["lipsync_high_available"] = True
    if app.schema is not None:  # no check configured: the key is left out
        body["schema"] = schema
    return body
