"""Name check of the log-only quality gate (Q1): is the new name heard where it was put?

Only a code and a score are logged, never the name or what was heard (C5). The threshold is a
starting point and has not been measured on real videos yet.
"""

from __future__ import annotations

import logging
import tempfile
from collections.abc import Sequence
from pathlib import Path

from vidgen.domain.name_match import closeness, sound_key
from vidgen.domain.quality import GateIssue, OutputExpectation
from vidgen.infrastructure.ffmpeg.runner import run_tool
from vidgen.ports import SpeechToText

logger = logging.getLogger(__name__)

PAD_S = 0.3  # audio kept either side of the slot
MAX_WORDS = 3  # Whisper may split one name into pieces
MIN_CLOSENESS = 0.75


def best_score(name: str, heard: Sequence[str], suffix: str) -> float:
    """How close the best run of heard words is to ``name`` (0..1), the honorific aside."""
    honorific = sound_key(suffix) if suffix else ""
    words = [word for word in heard if not honorific or sound_key(word) != honorific]
    best = 0.0
    for first in range(len(words)):
        for last in range(first + 1, min(first + MAX_WORDS, len(words)) + 1):
            said = "".join(words[first:last])
            if suffix:
                said = said.removesuffix(suffix) or said
            best = max(best, closeness(name.replace(" ", ""), said))
    return best


class NameHeardCheck:
    """Listens to each name slot of a finished video. It only logs; it never fails a row."""

    def __init__(
        self, stt: SpeechToText, ffmpeg_path: str, suffix: str, timeout_seconds: float
    ) -> None:
        self._stt = stt
        self._ffmpeg = ffmpeg_path
        self._suffix = suffix
        self._timeout = timeout_seconds

    def __call__(self, output: Path, expected: OutputExpectation, name: str) -> None:
        """Log whether ``name`` was heard in every slot."""
        try:
            score = min(
                (self._score(output, r.output, name) for r in expected.regions), default=1.0
            )
        except Exception:
            logger.warning("name check could not run")
            return
        heard = score >= MIN_CLOSENESS
        logger.log(
            logging.INFO if heard else logging.WARNING,
            "quality gate name check (log_only)",
            extra={"issues": "" if heard else str(GateIssue.NAME_NOT_HEARD), "score": score},
        )

    def _score(self, output: Path, region: tuple[float, float], name: str) -> float:
        start = max(region[0] - PAD_S, 0.0)
        with tempfile.TemporaryDirectory(prefix="vidgen-gate-") as folder:
            clip = Path(folder) / "slot.wav"
            run_tool(
                [self._ffmpeg, "-v", "error", "-ss", f"{start:.6f}",
                 "-t", f"{region[1] + PAD_S - start:.6f}", "-i", str(output),
                 "-vn", "-ac", "1", "-ar", "16000", str(clip)],
                self._timeout,
            )  # fmt: skip
            # No hint: telling Whisper the name would let a wrong render pass.
            words = self._stt.transcribe(clip)
        return best_score(name, [word.text for word in words], self._suffix)
