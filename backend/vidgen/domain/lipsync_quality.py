"""Which lip sync a batch is rendered with."""

from __future__ import annotations

from enum import StrEnum


class LipSyncQuality(StrEnum):
    """``STANDARD`` is MuseTalk (fast); ``HIGH`` is LatentSync (better mouth, far slower)."""

    STANDARD = "standard"
    HIGH = "high"
