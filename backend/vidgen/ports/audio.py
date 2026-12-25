"""Audio changes the pipeline asks the video engine for."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable


@runtime_checkable
class SlotSlower(Protocol):
    """Slows the picture of a name slot the same way the final encode does."""

    def slow_slot(
        self, template: Path, slot: tuple[float, float], extension_s: float, out: Path
    ) -> None:
        """Write ``template`` to ``out`` with ``slot`` slowed down to last ``extension_s`` longer.

        The sound outside the slot is kept and moves along with the picture.
        """
        ...


@runtime_checkable
class NameOnsetFinder(Protocol):
    """Finds where the old name begins when a slot starts a little inside it."""

    def name_onset(self, template: Path, start_s: float, floor_s: float) -> float:
        """The start to use for the slot at ``start_s``: at most ``start_s``, not below
        ``floor_s``."""
        ...


@runtime_checkable
class AudioStretcher(Protocol):
    """Speeds speech up the same way the final encode does."""

    def stretch_audio(self, audio: Path, factor: float, out: Path) -> None:
        """Write ``audio`` to ``out`` at ``factor`` times its length (below 1 is faster)."""
        ...
