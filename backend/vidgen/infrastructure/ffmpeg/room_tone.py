"""Finds a clean stretch of the template's own room noise.

A new voice recording has no room behind it, so the pause after a name would drop to complete
silence and sound cut. The render plays this stretch under the new part instead. Only steady
noise counts: speech, a breath or music would be heard a second time. If the template has no
such stretch, or its pauses are silent, there is nothing to play and the pause stays silent.
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from itertools import groupby
from pathlib import Path

from vidgen.infrastructure.ffmpeg.runner import run_tool

RATE = 16000
FRAME_S = 0.02
FLOOR_SHARE = 0.1  # the quietest tenth of the template shows how quiet its room is
MAX_FLOOR_DB = -40.0  # louder than this is speech, music or traffic, not room noise
MIN_FLOOR_DB = -75.0  # quieter than this is silence
STEADY_DB = 6.0  # room noise moves by a few dB; a breath rises further
EDGE_FRAMES = 2  # speech fades in and out at the ends of a pause
MIN_STRETCH_S = 0.3  # a shorter piece is heard as a repeating flutter
_LEVEL_KEY = "lavfi.astats.Overall.RMS_level"


def parse_levels(output: str) -> list[float]:
    """The level of every frame in dBFS, from the output of the level filter."""
    prefix = f"{_LEVEL_KEY}="
    return [
        float(line.removeprefix(prefix)) for line in output.splitlines() if line.startswith(prefix)
    ]


def quiet_stretch(
    levels: Sequence[float], slot: tuple[float, float] | None
) -> tuple[float, float] | None:
    """Start and end of the longest steady quiet part outside ``slot``, or None."""

    def outside(index: int) -> bool:
        start = index * FRAME_S
        return slot is None or start >= slot[1] or start + FRAME_S <= slot[0]

    # A slot slowed for a long name holds added silence. It says nothing about the room.
    heard = sorted(level for i, level in enumerate(levels) if outside(i) and level >= MIN_FLOOR_DB)
    floor = heard[int(len(heard) * FLOOR_SHARE)] if heard else MIN_FLOOR_DB
    if not MIN_FLOOR_DB < floor <= MAX_FLOOR_DB:
        return None

    def usable(index: int) -> bool:
        return outside(index) and abs(levels[index] - floor) <= STEADY_DB

    runs = [list(group) for quiet, group in groupby(range(len(levels)), usable) if quiet]
    longest = max(runs, key=len, default=[])[EDGE_FRAMES:-EDGE_FRAMES]
    if len(longest) * FRAME_S < MIN_STRETCH_S:
        return None
    return longest[0] * FRAME_S, (longest[-1] + 1) * FRAME_S


def find_room_tone(
    ffmpeg: str, template: Path, slot: tuple[float, float], timeout_seconds: float
) -> tuple[float, float] | None:
    """Measure ``template`` and return its best stretch of room noise, or None."""
    measure = (
        f"aresample={RATE},aformat=channel_layouts=mono,"
        f"asetnsamples=n={round(RATE * FRAME_S)}:p=0,astats=metadata=1:reset=1,"
        f"ametadata=mode=print:key={_LEVEL_KEY}:file=-"
    )
    command = [
        ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-i", str(template),
        "-vn", "-af", measure, "-f", "null", os.devnull,
    ]  # fmt: skip
    return quiet_stretch(parse_levels(run_tool(command, timeout_seconds).stdout), slot)
