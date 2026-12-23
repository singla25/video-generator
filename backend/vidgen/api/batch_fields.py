"""Checks on the choices sent with a batch upload."""

from __future__ import annotations

from vidgen.api.errors import VALIDATION_ERROR, ApiError
from vidgen.domain.lipsync_quality import LipSyncQuality
from vidgen.domain.providers import DataClass


def declared_data_class(fields: dict[str, str]) -> DataClass:
    """The declared data class: "real" when absent; "demo" needs ``confirm_demo=true`` (C5)."""
    raw = fields.get("data_class")
    if raw is None:
        return DataClass.REAL
    try:
        declared = DataClass(raw)
    except ValueError:
        raise ApiError(422, VALIDATION_ERROR) from None
    if declared is DataClass.DEMO and fields.get("confirm_demo") != "true":
        raise ApiError(422, VALIDATION_ERROR)
    return declared


def chosen_lipsync_quality(fields: dict[str, str], high_available: bool) -> LipSyncQuality:
    """The chosen lip sync; "standard" when absent, "high" only if it is set up here."""
    try:
        chosen = LipSyncQuality(fields.get("lipsync_quality", LipSyncQuality.STANDARD))
    except ValueError:
        raise ApiError(422, VALIDATION_ERROR) from None
    if chosen is LipSyncQuality.HIGH and not high_available:
        raise ApiError(422, VALIDATION_ERROR)
    return chosen
