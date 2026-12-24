"""The name slot also covers the honorific the voice says itself (DD-39)."""

from __future__ import annotations

import pytest

from vidgen.domain.slot_match import through_suffix
from vidgen.domain.values import Word


def word(text: str, start: float, end: float) -> Word:
    """A confidently heard word."""
    return Word(text, start, end, 0.9)


NAME = word("राहुल", 1.62, 1.94)
NEXT = word("इस", 3.52, 3.68)


@pytest.mark.parametrize("heard", ["जी", "जी,", "जी।", "Ji", "जि"])
def test_the_suffix_right_after_the_name_is_included(heard: str) -> None:
    after = word(heard, 1.94, 2.26)
    assert through_suffix(NAME, [NAME, after, NEXT], "जी") is after


def test_words_may_come_in_any_order() -> None:
    after = word("जी", 1.94, 2.26)
    assert through_suffix(NAME, [NEXT, after, NAME], " जी ") is after


def test_a_suffix_of_two_words_needs_both() -> None:
    first, second = word("भाई", 1.94, 2.2), word("साहब", 2.2, 2.6)
    assert through_suffix(NAME, [NAME, first, second], "भाई साहब") is second
    assert through_suffix(NAME, [NAME, first, NEXT], "भाई साहब") is NAME


@pytest.mark.parametrize("suffix", ["", "  ", "साहब"])
def test_without_that_suffix_the_name_stands_alone(suffix: str) -> None:
    assert through_suffix(NAME, [NAME, word("जी", 1.94, 2.26)], suffix) is NAME


@pytest.mark.parametrize("other", ["जा", "जो", "आपका", "?"])
def test_another_word_is_never_included(other: str) -> None:
    assert through_suffix(NAME, [NAME, word(other, 1.94, 2.2)], "जी") is NAME


def test_a_suffix_after_a_pause_belongs_to_the_next_sentence() -> None:
    assert through_suffix(NAME, [NAME, word("जी", 2.5, 2.8)], "जी") is NAME


def test_the_name_as_the_last_word() -> None:
    assert through_suffix(NAME, [NAME], "जी") is NAME
