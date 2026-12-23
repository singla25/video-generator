"""The picture under a very long name is slowed before the lips are made, not after."""

from __future__ import annotations

from pathlib import Path

import pytest

from vidgen.domain.timing import TimingPlan
from vidgen.services.slot_passes import slow_slots

FITS = TimingPlan(1.0, 0.0, 0.0, 0.0, 1.0, gap_s=0.25)
LONG = TimingPlan(0.85, 0.6, 0.5, 0.0, 2.1, gap_s=0.25)


class Slower:
    """Records what it was asked to slow."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[float, float], float, str]] = []

    def slow_slot(
        self, template: Path, slot: tuple[float, float], extension_s: float, out: Path
    ) -> None:
        self.calls.append((template.name, slot, extension_s, out.name))


def test_a_long_name_gets_a_slowed_template_and_a_longer_slot(tmp_path: Path) -> None:
    slower = Slower()
    made = slow_slots(slower, tmp_path / "t.mp4", [(1.0, 2.0)], [LONG], tmp_path)
    assert slower.calls == [("t.mp4", (1.0, 2.0), 0.5, "slowed0.mp4")]
    assert made.video.name == "slowed0.mp4"
    assert list(made.slots) == [(1.0, 2.5)]
    assert made.plans[0].extension_s == 0.0
    assert (made.plans[0].pause_absorbed_s, made.plans[0].gap_s) == (0.6, 0.25)


def test_later_slots_move_and_are_slowed_first(tmp_path: Path) -> None:
    slower = Slower()
    slots = [(1.0, 2.0), (4.0, 4.8)]
    made = slow_slots(slower, tmp_path / "t.mp4", slots, [LONG, LONG], tmp_path)
    assert [(call[0], call[1]) for call in slower.calls] == [
        ("t.mp4", (4.0, 4.8)),
        ("slowed1.mp4", (1.0, 2.0)),
    ]
    assert list(made.slots) == [(1.0, 2.5), pytest.approx((4.5, 5.8))]


@pytest.mark.parametrize(("slower", "plan"), [(Slower(), FITS), (object(), LONG)])
def test_nothing_changes_without_need_or_without_the_tool(
    tmp_path: Path, slower: object, plan: TimingPlan
) -> None:
    """A name that fits, or an encoder that cannot slow: exactly the steps as before."""
    made = slow_slots(slower, tmp_path / "t.mp4", [(1.0, 2.0)], [plan], tmp_path)
    assert made.video.name == "t.mp4"
    assert list(made.slots) == [(1.0, 2.0)]
    assert list(made.plans) == [plan]
