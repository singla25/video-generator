"""Wiring for the steps that unload one AI model before another needs the memory."""

from __future__ import annotations

from functools import partial

from vidgen.infrastructure.local_ai.careful_spelling import CarefulTransliterator
from vidgen.infrastructure.local_ai.factory import AiAdapters, release_models
from vidgen.ports import Transliterator
from vidgen.ports.rows import SpellingStore
from vidgen.services.preview_spelling import PreviewSpeller
from vidgen.settings import Settings


def spelling_model(ai: AiAdapters) -> Transliterator:
    """The speller; it unloads the voice and lip sync models only when it must load its own.

    A name made of initials and common names needs no model, so nothing is unloaded for it.
    """
    make_room = partial(release_models, ai.voice, ai.lipsync)
    if isinstance(ai.transliterator, CarefulTransliterator):
        return ai.transliterator.with_room(make_room)
    return ai.transliterator


def build_preview_speller(
    settings: Settings, ai: AiAdapters, store: SpellingStore
) -> PreviewSpeller | None:
    """Only local mode has a spelling model; the preview row is spelled by the worker."""
    if settings.ai_mode != "local":
        return None
    return PreviewSpeller(store, spelling_model(ai), "devanagari")
