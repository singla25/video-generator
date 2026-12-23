"""V1 polish: names with nothing to say are refused; a curly apostrophe is a normal apostrophe."""

from __future__ import annotations

import pytest

from vidgen.domain.codes import FailureCode
from vidgen.domain.validation import (
    RowInput,
    RowRules,
    RowValidator,
    plain_apostrophes,
    spoken_name_ok,
)

RULES = RowRules()


def verdict(name: str, spoken: str | None = None) -> FailureCode | None:
    """Primary fault of one row."""
    return RowValidator(RULES).validate(RowInput(2, name, "A1", spoken)).code


@pytest.mark.parametrize("name", ["---", ".", "...", "'", "- .", "\u093e"])
def test_a_name_without_a_letter_is_refused(name: str) -> None:
    """A dash or a dot would become a video that only says the honorific."""
    assert verdict(name) is FailureCode.INVALID_ROW_EMPTY_NAME


def test_a_spoken_name_without_a_letter_is_refused() -> None:
    """The spoken name is what the voice says, so it needs a letter too."""
    assert verdict("Asha", "---") is FailureCode.INVALID_ROW_EMPTY_NAME
    assert not spoken_name_ok("---", RULES)


@pytest.mark.parametrize("name", ["Om", "S. K. Iyer", "O'Brien", "Anne-Marie", "\u0913\u092e"])
def test_real_names_still_pass(name: str) -> None:
    """One letter is enough; punctuation inside a name stays allowed."""
    assert verdict(name) is None


@pytest.mark.parametrize("name", ["123", "\U0001f600", "1-2"])
def test_other_characters_keep_their_own_code(name: str) -> None:
    """Digits and emoji are wrong characters, not an empty name."""
    assert verdict(name) is FailureCode.INVALID_ROW_BAD_CHARACTERS


@pytest.mark.parametrize("mark", ["\u2018", "\u2019", "\u02bc"])
def test_curly_apostrophes_become_plain(mark: str) -> None:
    """Excel types a curly apostrophe by itself."""
    assert plain_apostrophes(f"O{mark}Brien") == "O'Brien"
