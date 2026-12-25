"""Each slot is moved to where its old name begins, never into the slot before it."""

from __future__ import annotations

from pathlib import Path

from vidgen.services.slot_passes import from_name_onsets


class _Finder:
    def __init__(self) -> None:
        self.floors: list[float] = []

    def name_onset(self, template: Path, start_s: float, floor_s: float) -> float:
        self.floors.append(floor_s)
        return start_s - 0.1


def test_every_slot_is_moved_and_keeps_its_end() -> None:
    finder = _Finder()
    slots = from_name_onsets(finder, Path("t.mp4"), [(1.0, 1.5), (3.0, 3.5)])
    assert list(slots) == [(0.9, 1.5), (2.9, 3.5)]
    assert finder.floors == [0.0, 1.5]


def test_an_engine_that_cannot_listen_leaves_the_slots_alone() -> None:
    assert from_name_onsets(object(), Path("t.mp4"), [(1.0, 1.5)]) == [(1.0, 1.5)]
