"""Finds where the old name really begins when the slot starts a little inside it.

Speech-to-text places the start of a word late at times, and the slot field takes tenths of a
second. The sound between the real start and the slot is then kept, so the viewer hears the first
syllable of the old name before the new one ("ra-Priya" sounds like "Riya").
"""

from __future__ import annotations

import os
from collections.abc import Sequence
from pathlib import Path

from vidgen.infrastructure.ffmpeg.room_tone import parse_levels
from vidgen.infrastructure.ffmpeg.runner import run_tool

RATE = 16000
WINDOW_S = 0.01
REACH_S = 0.2  # the furthest a late slot start is moved back
MIN_PAUSE_S = 0.04  # a shorter dip can be a stop sound inside a word
AHEAD_S = 0.3  # after the start, to know how loud the name is
QUIET_BELOW_DB = 26.0  # this far under the name's loudest window is a pause
_LEVEL_KEY = "lavfi.astats.Overall.RMS_level"


def onset_in(levels: Sequence[float], start: float) -> float:
    """``start`` moved back to the end of the nearest pause within reach, else ``start`` itself.

    ``levels`` holds the level of each window in dBFS; the first window begins at time 0.
    """
    at = round(start / WINDOW_S)
    name = levels[max(at, 0) : at + round(AHEAD_S / WINDOW_S)]
    threshold = max(name, default=float("-inf")) - QUIET_BELOW_DB
    needed = round(MIN_PAUSE_S / WINDOW_S)
    quiet = 0
    end = at  # the window after the pause being counted
    for index in range(
        min(at, len(levels)) - 1, max(at - round(REACH_S / WINDOW_S), 0) - 1 - needed, -1
    ):
        if index < 0:
            break
        if levels[index] <= threshold:
            end = index + 1 if quiet == 0 else end
            quiet += 1
            if quiet == needed:
                return start if end >= at else end * WINDOW_S
        else:
            quiet = 0
    return start


def find_name_onset(
    ffmpeg: str, template: Path, start: float, floor_s: float, timeout_seconds: float
) -> float:
    """Where the name of the slot at ``start`` begins, never before ``floor_s``."""
    first = max(start - REACH_S - MIN_PAUSE_S, 0.0)
    measure = (
        f"atrim=start={first:.6f}:end={start + AHEAD_S:.6f},asetpts=PTS-STARTPTS,"
        f"aresample={RATE},aformat=channel_layouts=mono,"
        f"asetnsamples=n={round(RATE * WINDOW_S)}:p=0,astats=metadata=1:reset=1,"
        f"ametadata=mode=print:key={_LEVEL_KEY}:file=-"
    )
    command = [
        ffmpeg, "-hide_banner", "-nostdin", "-v", "error", "-i", str(template),
        "-vn", "-af", measure, "-f", "null", os.devnull,
    ]  # fmt: skip
    levels = parse_levels(run_tool(command, timeout_seconds).stdout)
    onset = onset_in(levels, start - first)
    return start if onset == start - first else max(first + onset, floor_s)
