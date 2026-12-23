"""Speaks a name several times and keeps the take that is heard best.

The voice model answers differently every time, and a short text such as a name sometimes comes
out unclear. Whisper listens to every take without being told the name. Only scores are logged,
never the name or what was heard (C5).
"""

from __future__ import annotations

import logging
import shutil
import unicodedata
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory

from vidgen.domain.name_match import closeness
from vidgen.domain.name_spelling import has_latin
from vidgen.domain.values import Word
from vidgen.infrastructure.local_ai._common import atomic_output
from vidgen.infrastructure.local_ai.gate_speech import best_score
from vidgen.ports import SpeechToText, VoiceCloner

logger = logging.getLogger(__name__)

Score = tuple[float, float, float]
NOT_HEARD: Score = (-1.0, 0.0, 0.0)  # the listener failed: worse than any take it could judge
NUKTA = "\u093c"
RAMBLING_RATIO = 1.5  # this much longer than the middle take: noise or extra sounds after the name
# A take heard exactly right and at least this surely needs no further tries. Measured on the Mac
# with six names: Whisper is 0.57 to 0.81 sure of takes it hears exactly right.
CLEAR_CONFIDENCE = 0.6
MAX_TAIL_S = 0.5  # sound that goes on longer than this after the last word is not a clean take


@dataclass(frozen=True)
class _Take:
    """One recording and how well it was heard.

    The score holds the closeness to the name, then 1.0 if the vowels are right as well
    (closeness ignores them), then how sure the listener was.
    """

    path: Path
    seconds: float
    score: Score
    clear: bool  # nothing but the name was heard, and surely


def _letters(text: str) -> str:
    """Letters and vowel signs only; nukta and the two ways to write a nasal do not matter."""
    plain = unicodedata.normalize("NFD", text).casefold().replace("ँ", "ं").replace(NUKTA, "")
    return "".join(char for char in plain if unicodedata.category(char)[0] in "LM")


def _best(takes: Sequence[_Take]) -> _Take:
    """The take heard best among those of a normal length; the first one wins a tie."""
    limit = median(take.seconds for take in takes) * RAMBLING_RATIO
    return max((take for take in takes if take.seconds <= limit), key=lambda take: take.score)


def _nothing() -> None:
    return None


def _call_if_present(model: object, method: str) -> None:
    action = getattr(model, method, None)
    if callable(action):
        action()


class BestOfTakes:
    """``VoiceCloner`` port around another one; it never makes a row fail by itself."""

    def __init__(
        self,
        voice: VoiceCloner,
        listener: SpeechToText,
        *,
        takes: int,
        suffix: str,
        tidy: Callable[[], None] = _nothing,
    ) -> None:
        if takes < 1:
            raise ValueError("takes must be at least 1")
        self._voice = voice
        self._listener = listener
        self._takes = takes
        self._suffix = suffix.strip()
        self._tidy = tidy  # gives memory back before the lip sync starts

    def synthesize(self, text: str, voice_sample: Path, out: Path) -> float:
        """Write the best take to ``out`` and return its duration in seconds.

        Stops early once a take is heard exactly right: more tries could not improve it. A take
        that fails or is empty is skipped. If none is usable the last error is raised, or 0.0 is
        returned when no take failed but all were empty.
        """
        name = text.strip()
        if self._suffix:
            name = name.removesuffix(self._suffix).strip() or name
        try:
            with TemporaryDirectory(prefix="vidgen-takes-") as folder:
                takes = self._record(text, name, voice_sample, Path(folder))
                if not takes:
                    return 0.0
                best = _best(takes)
                with atomic_output(out) as tmp:
                    shutil.copyfile(best.path, tmp)
                return best.seconds
        finally:
            self._tidy()

    def _record(self, text: str, name: str, voice_sample: Path, folder: Path) -> list[_Take]:
        takes: list[_Take] = []
        error: Exception | None = None
        for number in range(1, self._takes + 1):
            path = folder / f"take-{number}.wav"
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
            score, clear = self._listen(path, name, seconds)
            takes.append(_Take(path, seconds, score, clear))
            # In the message, because the JSON log drops unknown fields. Numbers only (C5).
            logger.info(
                "voice take %d scored: closeness %.2f, exact %d, confidence %.2f, %.2f s, clear %d",
                number,
                *score,
                seconds,
                clear,
            )
            if clear:
                break
        if not takes and error is not None:
            raise error
        return takes

    def _listen(self, take: Path, name: str, seconds: float) -> tuple[Score, bool]:
        try:
            words = self._listener.transcribe(take)  # no hint: it would hide a bad take
        except Exception as exc:
            logger.warning("a voice take was not heard", extra={"error_type": type(exc).__name__})
            return NOT_HEARD, False
        if not words:
            return (0.0, 0.0, 0.0), False
        confidence = sum(word.confidence for word in words) / len(words)
        score = best_score(name, [word.text for word in words], self._suffix)
        exact = self._only_the_name(name, words)
        clear = exact and confidence >= CLEAR_CONFIDENCE and seconds - words[-1].end_s <= MAX_TAIL_S
        return (score, float(exact), confidence), clear

    def _only_the_name(self, name: str, words: Sequence[Word]) -> bool:
        """True if the name (and honorific) was heard, vowels included, and nothing else."""
        said = _letters("".join(word.text for word in words))
        wanted = _letters(name)
        if said in (wanted, wanted + _letters(self._suffix)):
            return True
        # English letters on either side cannot be compared by spelling; the consonants must do.
        return has_latin(name + said) and closeness(wanted, said) == 1.0

    def warm_up(self) -> None:
        """Load the voice model; the listener is warmed up as an adapter of its own."""
        _call_if_present(self._voice, "warm_up")

    def release(self) -> None:
        """Free both models; they load again on the next use."""
        _call_if_present(self._voice, "release")
        _call_if_present(self._listener, "release")
