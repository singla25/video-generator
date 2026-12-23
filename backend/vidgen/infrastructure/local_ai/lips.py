"""Outline of the lips in each template frame, cached per template.

The paste uses it to stay on the lips and leave the moustache alone. The points come from the
same face-landmark model that finds the face boxes; a model without it gives ``None`` and the
paste falls back to its ellipse.
"""

from __future__ import annotations

import json
import logging
import os
from contextlib import suppress
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

LIP_POINTS = slice(48, 68)  # the mouth in the 68-point face layout

Lips = list[tuple[int, int]] | None


class LipCache:
    """Lip points per template as JSON (numbers only, no personal data)."""

    def __init__(self, folder: Path) -> None:
        self._folder = folder

    def get(self, key: str) -> list[Lips]:
        """Every cached frame for ``key`` from the first one on; empty if nothing is known."""
        try:
            raw = json.loads(self._path(key).read_text())
            return [None if f is None else [(int(x), int(y)) for x, y in f] for f in raw]
        except (FileNotFoundError, ValueError, TypeError):
            logger.info("lip cache miss", extra={"cached": False})
            return []

    def put(self, key: str, lips: list[Lips]) -> None:
        """Store ``lips`` (atomic write)."""
        self._folder.mkdir(parents=True, exist_ok=True)
        path = self._path(key)
        tmp = path.with_suffix(f".{os.getpid()}.part")
        try:
            tmp.write_text(json.dumps(lips))
            os.replace(tmp, path)
        finally:
            with suppress(FileNotFoundError):
                tmp.unlink()

    def _path(self, key: str) -> Path:
        return self._folder / f"{key}-lips.json"


def lips_for(cache: LipCache, preprocessing: Any, key: str, frames: list[Any]) -> list[Lips]:
    """Lip points for every frame; only frames not seen before are searched."""
    find = getattr(preprocessing, "_kp", None)
    if find is None:
        return [None] * len(frames)
    known = cache.get(key)
    if len(known) >= len(frames):
        return known[: len(frames)]
    for frame in frames[len(known) :]:
        points = find(frame)
        known.append(None if points is None else [(int(x), int(y)) for x, y in points[LIP_POINTS]])
    cache.put(key, known)
    return known
