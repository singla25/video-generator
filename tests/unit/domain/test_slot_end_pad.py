"""The suggested slot end gets a little room: speech-to-text ends a word slightly early."""

from __future__ import annotations

import pytest

from vidgen.domain.slot_match import WORD_END_PAD_S, padded_end
from vidgen.domain.values import Word


def word(start_s: float, end_s: float) -> Word:
    return Word(text="x", start_s=start_s, end_s=end_s, confidence=0.9)


NAME = word(1.6, 2.1)


def test_end_is_padded_when_a_pause_follows() -> None:
    assert padded_end(NAME, [NAME, word(3.5, 4.0)], 10.0) == pytest.approx(2.1 + WORD_END_PAD_S)


def test_pad_stops_at_the_next_word() -> None:
    assert padded_end(NAME, [word(2.13, 2.5), NAME], 10.0) == pytest.approx(2.13)


def test_pad_stops_at_the_end_of_the_video() -> None:
    assert padded_end(NAME, [NAME], 2.15) == pytest.approx(2.15)


def test_end_never_moves_earlier_when_words_overlap() -> None:
    assert padded_end(NAME, [NAME, word(2.05, 2.5)], 10.0) == pytest.approx(2.1)
