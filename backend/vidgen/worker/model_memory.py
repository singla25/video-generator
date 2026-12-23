"""Wiring for the steps that unload one AI model before another needs the memory."""

from __future__ import annotations

from functools import partial

from vidgen.infrastructure.local_ai.factory import AiAdapters, release_models
from vidgen.ports import Storage
from vidgen.ports.rows import SpellingStore, WaitingSpeakerStore
from vidgen.services.preview_spelling import PreviewSpeller
from vidgen.services.speech_cache import VoicesFirst
from vidgen.settings import Settings


def build_preview_speller(
    settings: Settings, ai: AiAdapters, store: SpellingStore
) -> PreviewSpeller | None:
    """Only local mode has a spelling model; the preview row is spelled by the worker."""
    if settings.ai_mode != "local":
        return None
    room = partial(release_models, ai.voice, ai.lipsync)
    return PreviewSpeller(store, ai.transliterator, "devanagari", room)


def build_voices_first(
    settings: Settings, ai: AiAdapters, storage: Storage, store: WaitingSpeakerStore
) -> VoicesFirst | None:
    """Speak a batch's names before lip syncing them; off unless the setting asks for it."""
    if settings.ai_mode != "local" or not settings.voices_first:
        return None
    return VoicesFirst(
        storage=storage,
        store=store,
        voice=ai.voice,
        suffix=settings.spoken_suffix,
        before=partial(release_models, ai.lipsync),
        after=partial(release_models, ai.voice),
    )
