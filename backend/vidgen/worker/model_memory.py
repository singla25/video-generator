"""Wiring for the steps that unload one AI model before another needs the memory."""

from __future__ import annotations

from collections.abc import Callable
from functools import partial

from vidgen.infrastructure.local_ai.factory import AiAdapters, release_models
from vidgen.ports.rows import SpellingStore
from vidgen.services.preview_spelling import PreviewSpeller
from vidgen.settings import Settings


def spelling_room(ai: AiAdapters) -> Callable[[], None]:
    """Unload the voice and lip sync models, to make room for the spelling model."""
    return partial(release_models, ai.voice, ai.lipsync)


def build_preview_speller(
    settings: Settings, ai: AiAdapters, store: SpellingStore
) -> PreviewSpeller | None:
    """Only local mode has a spelling model; the preview row is spelled by the worker."""
    if settings.ai_mode != "local":
        return None
    return PreviewSpeller(store, ai.transliterator, "devanagari", spelling_room(ai))
