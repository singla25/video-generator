"""Audio changes the pipeline asks the video engine for."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable


@runtime_checkable
class AudioStretcher(Protocol):
    """Speeds speech up the same way the final encode does."""

    def stretch_audio(self, audio: Path, factor: float, out: Path) -> None:
        """Write ``audio`` to ``out`` at ``factor`` times its length (below 1 is faster)."""
        ...
