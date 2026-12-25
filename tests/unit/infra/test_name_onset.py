"""A slot that starts a little inside the old name is moved back to where the name begins."""

from __future__ import annotations

import pytest

from vidgen.infrastructure.ffmpeg.onset import WINDOW_S, onset_in

QUIET, LOUD = -52.0, -14.0


def _levels(*parts: tuple[float, float]) -> list[float]:
    """Levels per window from ``(seconds, dB)`` parts."""
    return [level for seconds, level in parts for _ in range(round(seconds / WINDOW_S))]


def test_late_start_moves_back_to_the_end_of_the_pause() -> None:
    levels = _levels((0.1, LOUD), (0.06, QUIET), (0.4, LOUD))
    assert onset_in(levels, start=0.27) == pytest.approx(0.16)


@pytest.mark.parametrize("start", [0.12, 0.16])
def test_start_inside_the_pause_or_at_the_onset_is_kept(start: float) -> None:
    levels = _levels((0.1, LOUD), (0.06, QUIET), (0.4, LOUD))
    assert onset_in(levels, start=start) == start


def test_start_is_kept_when_the_words_run_together() -> None:
    assert onset_in(_levels((0.6, LOUD)), start=0.3) == 0.3


def test_a_very_short_dip_is_not_a_pause() -> None:
    levels = _levels((0.1, LOUD), (0.02, QUIET), (0.4, LOUD))
    assert onset_in(levels, start=0.2) == 0.2


def test_a_pause_further_back_than_the_reach_is_ignored() -> None:
    levels = _levels((0.1, QUIET), (0.5, LOUD))
    assert onset_in(levels, start=0.4) == 0.4


@pytest.mark.parametrize("levels", [[], [float("-inf")] * 40])
def test_no_sound_keeps_the_start(levels: list[float]) -> None:
    assert onset_in(levels, start=0.2) == 0.2


def test_digital_silence_counts_as_a_pause() -> None:
    levels = _levels((0.1, float("-inf")), (0.4, LOUD))
    assert onset_in(levels, start=0.2) == pytest.approx(0.1)
