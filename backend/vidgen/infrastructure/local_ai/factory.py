"""Chooses fake or local AI adapters from ``Settings.ai_mode`` (AC1, AC2, AC7, AC8)."""

from __future__ import annotations

import gc
import logging
import math
import os
import sys
from dataclasses import dataclass
from functools import partial
from pathlib import Path

from vidgen.infrastructure.fakes import (
    FakeLipSyncer,
    FakeSpeechToText,
    FakeTransliterator,
    FakeVoiceCloner,
)
from vidgen.infrastructure.local_ai import face_points, mouth_paste
from vidgen.infrastructure.local_ai.careful_spelling import CarefulTransliterator
from vidgen.infrastructure.local_ai.guard import SingleRenderGuard
from vidgen.infrastructure.local_ai.latentsync import LatentSyncLipSyncer
from vidgen.infrastructure.local_ai.lipsync import MuseTalkLipSyncer
from vidgen.infrastructure.local_ai.loaders import MUSETALK_REPO_DIR
from vidgen.infrastructure.local_ai.stt import FasterWhisperSpeechToText
from vidgen.infrastructure.local_ai.takes import BestOfTakes
from vidgen.infrastructure.local_ai.transliterate import QwenTransliterator
from vidgen.infrastructure.local_ai.tts import ChatterboxVoiceCloner
from vidgen.ports import LipSyncer, SpeechToText, Transliterator, VoiceCloner
from vidgen.ports.warmup import Warmable
from vidgen.settings import Settings

logger = logging.getLogger(__name__)

LOCAL_WORKER_THREADS = 1
MIN_LABEL_SHARE = 0.10  # C2: the AI label covers at least 10 % of the frame height
ROUNDING_TOLERANCE = 1e-9
OFFLINE_ENV = {
    "HF_HUB_OFFLINE": "1",
    "TRANSFORMERS_OFFLINE": "1",
    "PYTORCH_ENABLE_MPS_FALLBACK": "1",
}
LEGACY_WHISPER_DIR = "whisper"
WHISPER_DIRS = {"small": "whisper-small", "medium": "whisper-medium"}
QWEN_DIR, CHATTERBOX_DIR, MUSETALK_DIR = "qwen", "chatterbox", "musetalk"
FAKE_BANNER = "Fake AI: beep stands in"
LOCAL_BANNER = "Local AI"
UNVERIFIED_WEIGHTS = (
    "MediaPipe face_landmarker bundle (model cards say Apache-2.0; not confirmed for the bundle)",
)


def whisper_weights_dir(weights_root: Path, size: str) -> Path:
    """Folder holding the Whisper weights for ``size``; creates nothing.

    ``small`` falls back to the legacy ``whisper`` folder when ``whisper-small`` is absent.
    """
    name = WHISPER_DIRS.get(size)
    if name is None:
        raise ValueError(f"unknown whisper size {size!r}; use one of {sorted(WHISPER_DIRS)}")
    folder = weights_root / name
    if size == "small" and not folder.exists():
        return weights_root / LEGACY_WHISPER_DIR
    return folder


@dataclass(frozen=True)
class AiAdapters:
    """The four AI ports for the chosen mode."""

    stt: SpeechToText
    transliterator: Transliterator
    voice: VoiceCloner
    lipsync: LipSyncer
    lipsync_high: LipSyncer | None = None


def release_models(*models: object) -> None:
    """Unload every model that can be unloaded and give the graphics memory back."""
    for model in models:
        release = getattr(model, "release", None)
        if callable(release):
            release()
    gc.collect()
    torch = sys.modules.get("torch")
    if torch is not None and torch.backends.mps.is_available():
        torch.mps.empty_cache()


def build_ai_adapters(settings: Settings) -> AiAdapters:
    """Fake adapters, or real ones that load their models lazily on first use."""
    if settings.ai_mode == "fake":
        return AiAdapters(
            stt=FakeSpeechToText(),
            transliterator=FakeTransliterator(),
            voice=FakeVoiceCloner(),
            lipsync=FakeLipSyncer(),
        )
    os.environ.update(OFFLINE_ENV)
    root = settings.local_ai_weights_dir
    guard = SingleRenderGuard()
    stt = FasterWhisperSpeechToText(whisper_weights_dir(root, settings.whisper_size))
    voice: ChatterboxVoiceCloner | BestOfTakes = ChatterboxVoiceCloner(root / CHATTERBOX_DIR)
    if settings.voice_takes > 1:
        voice = BestOfTakes(
            voice,
            stt,
            takes=settings.voice_takes,
            suffix=settings.spoken_suffix,
            tidy=partial(release_models, stt),
        )
    lipsync = MuseTalkLipSyncer(root / MUSETALK_DIR, guard=guard)
    high = None
    if settings.latentsync_dir is not None:
        high = LatentSyncLipSyncer(
            settings.latentsync_dir,
            guard=guard,
            free_memory=partial(release_models, stt, voice, lipsync),
            paste=partial(_paste_mouths, _musetalk_models(root) / face_points.MODEL_FILE),
        )
    return AiAdapters(
        stt=stt,
        transliterator=CarefulTransliterator(QwenTransliterator(root / QWEN_DIR)),
        voice=voice,
        lipsync=lipsync,
        lipsync_high=high,
    )


def _musetalk_models(root: Path) -> Path:
    """MuseTalk reads ``./models`` from inside its clone."""
    return root / MUSETALK_DIR / MUSETALK_REPO_DIR / "models"


def _paste_mouths(face_model: Path, originals: Path, made: Path) -> None:
    """The mouth-only paste, with the face model that MuseTalk's setup downloads."""
    mouth_paste.paste_mouths(originals, made, face_points.FaceFinder(face_model))


def warmable_adapters(adapters: AiAdapters) -> list[Warmable]:
    """The adapters that load a model of their own (speech, voice, lip sync), in that order."""
    candidates: tuple[object, ...] = (adapters.stt, adapters.voice, adapters.lipsync)
    return [adapter for adapter in candidates if isinstance(adapter, Warmable)]


def effective_worker_threads(settings: Settings) -> int:
    """One thread in local mode (the models need the memory); otherwise the configured count."""
    return LOCAL_WORKER_THREADS if settings.ai_mode == "local" else settings.worker_threads


def describe_mode(settings: Settings) -> str:
    """Short text for the UI banner."""
    return LOCAL_BANNER if settings.ai_mode == "local" else FAKE_BANNER


def log_startup_warning(settings: Settings) -> None:
    """In local mode, warn that two lip-sync weights have unverified licences (ADR-012)."""
    if settings.ai_mode == "local":
        logger.warning(
            "local AI mode: development use only until licences are verified",
            extra={"unverified_weights": list(UNVERIFIED_WEIGHTS)},
        )


def local_label_band_height(settings: Settings, frame_h: int) -> int:
    """Label band height for the local pipeline: >= 10 % for the band, else 0."""
    if settings.label_style != "band":
        return 0
    share = max(settings.label_band_share, MIN_LABEL_SHARE)
    return math.ceil(frame_h * share - ROUNDING_TOLERANCE)
