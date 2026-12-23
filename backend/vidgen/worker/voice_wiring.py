"""Worker builder for names that are spoken before their row is rendered."""

from __future__ import annotations

from functools import partial
from typing import Protocol

from vidgen.infrastructure.local_ai.factory import release_models
from vidgen.ports import LipSyncer, Storage, VoiceCloner
from vidgen.ports.rows import WaitingSpeakerStore
from vidgen.services.speech_cache import ROWS_PER_PASS, VoicesFirst
from vidgen.settings import Settings


class SpeakingModels(Protocol):
    """The adapters that share the memory."""

    @property
    def voice(self) -> VoiceCloner:
        """The voice model."""
        ...

    @property
    def lipsync(self) -> LipSyncer:
        """The lip sync model."""
        ...


def build_speech(
    settings: Settings, ai: SpeakingModels, storage: Storage, store: WaitingSpeakerStore
) -> VoicesFirst | None:
    """Audio prepared on this computer; None in modal mode, where the cloud speaks.

    Every row uses the audio a person listened to. ``voices_first`` also prepares names nobody
    asked for; a pass has a time limit, so it takes fewer rows when each is spoken several times.
    """
    if settings.ai_mode == "modal":
        return None
    return VoicesFirst(
        storage=storage,
        store=store,
        voice=ai.voice,
        suffix=settings.spoken_suffix,
        before=partial(release_models, ai.lipsync),
        after=partial(release_models, ai.voice),
        page=max(1, ROWS_PER_PASS // settings.voice_takes),
        ahead=settings.ai_mode == "local" and settings.voices_first,
    )
