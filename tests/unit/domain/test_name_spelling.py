"""Spelling names without a model: initials, common names, and the check on a model's answer."""

from __future__ import annotations

import pytest

from vidgen.domain.common_names import _FIRST_NAMES, _SURNAMES, _TITLES, COMMON_NAMES
from vidgen.domain.name_spelling import (
    has_latin,
    is_shouting,
    known_spelling,
    name_parts,
    sounds_like,
)


def spell(name: str) -> list[str | None]:
    shouting = is_shouting(name)
    return [known_spelling(part, shouting=shouting) for part in name_parts(name)]


@pytest.mark.parametrize(
    ("name", "spelled"),
    [
        ("S. K. Iyer", ["एस", "के", "अय्यर"]),
        ("S.K.Iyer", ["एस", "के", "अय्यर"]),
        ("SK Iyer", ["एस के", "अय्यर"]),
        ("S K IYER", ["एस", "के", "अय्यर"]),
        ("AK SHARMA", ["ए के", "शर्मा"]),
        ("RKS Verma", ["आर के एस", "वर्मा"]),
        ("Ananya", ["अनन्या"]),
        ("ADITYA singh", ["आदित्य", "सिंह"]),
        ("Dr. Mohd. Asif", ["डॉक्टर", "मोहम्मद", "आसिफ"]),
        ("Om", ["ओम"]),
        # What the model got wrong on the Mac:
        ("Vinod Chhikara", ["विनोद", "छिकारा"]),
        ("Tejpal Sangwan", ["तेजपाल", "सांगवान"]),
        ("Omvati Kharb", ["ओमवती", "खरब"]),
        ("Jyotsna Bhadoria", ["ज्योत्स्ना", "भदौरिया"]),
        ("OM PRAKASH", ["ओम", "प्रकाश"]),
        ("राहुल Sharma", ["राहुल", "शर्मा"]),
    ],
)
def test_names_that_need_no_model(name: str, spelled: list[str]) -> None:
    assert spell(name) == spelled


@pytest.mark.parametrize("name", ["Zorawar", "AJU SHARMA", "DE SHARMA", "Sk Alam", "O'Brien"])
def test_a_part_nobody_wrote_down_is_left_to_the_model(name: str) -> None:
    assert spell(name)[0] is None


@pytest.mark.parametrize("name", ["", " ", ".", "---", ". - ."])
def test_a_name_without_letters_has_no_parts(name: str) -> None:
    assert name_parts(name) == []


def test_every_entry_of_the_list_is_well_formed() -> None:
    seen: set[str] = set()
    for entry in f"{_TITLES} {_SURNAMES} {_FIRST_NAMES}".split():
        hindi, _, romans = entry.partition("=")
        assert hindi, entry
        assert not has_latin(hindi), entry
        assert all("\u0900" <= char <= "\u097f" for char in hindi), entry
        for roman in romans.split(","):
            assert roman.isascii(), entry
            assert roman.isalpha(), entry
            assert roman.islower(), entry
            assert roman not in seen, f"{roman} is listed twice"
            seen.add(roman)
    assert len(COMMON_NAMES) == len(seen)


@pytest.mark.parametrize(
    ("part", "spelling"),
    [("Kejriwal", "केजरीवाल"), ("Arora", "अरोड़ा"), ("O'Brien", "ओब्रायन"), ("Chhikara", "छिकारा")],
)
def test_a_right_answer_is_accepted(part: str, spelling: str) -> None:
    assert sounds_like(part, spelling)


@pytest.mark.parametrize(
    ("part", "spelling"),
    [
        ("Jain", "जयंत"),
        ("Kadian", "सुरेश"),
        ("Kadian", "Kadian"),
        ("Kadian", "काdियान"),
        ("Kadian", ""),
        ("Kadian", " "),
        ("Kadian", "का, दियान"),
    ],
)
def test_a_wrong_word_or_script_is_refused(part: str, spelling: str) -> None:
    assert not sounds_like(part, spelling)
