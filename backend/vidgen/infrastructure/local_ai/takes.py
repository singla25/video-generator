"""Speaks a name several times and keeps the take that is heard best.

The voice model answers differently every time, and a short text such as a name sometimes comes
out unclear. Whisper listens to every take without being told the name. Only scores are logged,
never the name or what was heard (C5).
"""

from __future__ import annotations

import logging
import shutil
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from vidgen.infrastructure.local_ai._common import atomic_output
from vidgen.infrastructure.local_ai.gate_speech import best_score
from vidgen.ports import SpeechToText, VoiceCloner

logger = logging.getLogger(__name__)

NOT_HEARD = (-1.0, 0.0)  # the listener failed: worse than any take it could judge


@dataclass(frozen=True)
class _Take:
    """One recording: how close it sounds to the name, then how sure the listener was."""

    path: Path
    seconds: float
    score: tuple[float, float]


def _call_if_present(model: object, method: str) -> None:
    action = getattr(model, method, None)
    if callable(action):
        action()


class BestOfTakes:
    """``VoiceCloner`` port around another one; it never makes a row fail by itself."""

    def __init__(
        self, voice: VoiceCloner, listener: SpeechToText, *, takes: int, suffix: str
    ) -> None:
        if takes < 1:
            raise ValueError("takes must be at least 1")
        self._voice = voice
        self._listener = listener
        self._takes = takes
        self._suffix = suffix.strip()

    def synthesize(self, text: str, voice_sample: Path, out: Path) -> float:
        """Write the best take to ``out`` and return its duration in seconds.

        A take that fails or is empty is skipped. If none is usable the last error is raised,
        or 0.0 is returned when no take failed but all were empty.
        """
        name = text.strip()
        if self._suffix:
            name = name.removesuffix(self._suffix).strip() or name
        with TemporaryDirectory(prefix="vidgen-takes-") as folder:
            best: _Take | None = None
            error: Exception | None = None
            for number in range(1, self._takes + 1):
                path = Path(folder) / f"take-{number}.wav"
                try:
                    seconds = self._voice.synthesize(text, voice_sample, path)
                except Exception as exc:
                    error = exc
                    logger.warning(
                        "a voice take failed",
                        extra={"take": number, "error_type": type(exc).__name__},
                    )
                    continue
                if seconds <= 0:
                    continue
                take = _Take(path, seconds, self._listen(path, name))
                logger.info(
                    "voice take scored",
                    extra={"take": number, "score": take.score[0], "confidence": take.score[1]},
                )
                if best is None or take.score > best.score:
                    best = take
            if best is None:
                if error is not None:
                    raise error
                return 0.0
            with atomic_output(out) as tmp:
                shutil.copyfile(best.path, tmp)
            return best.seconds

    def _listen(self, take: Path, name: str) -> tuple[float, float]:
        try:
            words = self._listener.transcribe(take)  # no hint: it would hide a bad take
        except Exception as exc:
            logger.warning("a voice take was not heard", extra={"error_type": type(exc).__name__})
            return NOT_HEARD
        if not words:
            return (0.0, 0.0)
        confidence = sum(word.confidence for word in words) / len(words)
        return (best_score(name, [word.text for word in words], self._suffix), confidence)

    def warm_up(self) -> None:
        """Load the voice model; the listener is warmed up as an adapter of its own."""
        _call_if_present(self._voice, "warm_up")

    def release(self) -> None:
        """Free both models; they load again on the next use."""
        _call_if_present(self._voice, "release")
        _call_if_present(self._listener, "release")
