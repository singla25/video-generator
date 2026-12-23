"""Splits a written name into parts and spells the ones that need no language model.

Initials ("S. K.", "SK") are read letter by letter, common names come from a hand-written list,
and what a model answers for the rest is only accepted if it sounds like the name.
"""

from __future__ import annotations

import re
import unicodedata

from vidgen.domain.common_names import COMMON_NAMES, LETTER_NAMES
from vidgen.domain.name_match import closeness

MIN_SOUND_MATCH = 0.7  # refuses wrong words, accepts every spelling of the list but a few
MAX_INITIALS = 3
_SEPARATORS = re.compile(r"[\s.\-]+")
_VOWELS = frozenset("aeiouy")


def _plain(part: str) -> str:
    """Lower case without accents or apostrophes, for the look-up."""
    letters = unicodedata.normalize("NFKD", part).casefold()
    return "".join(char for char in letters if char.isascii() and char.isalpha())


def has_latin(text: str) -> bool:
    """True if ``text`` holds a Latin letter."""
    return any(char.isalpha() and "LATIN" in unicodedata.name(char, "") for char in text)


def name_parts(name: str) -> list[str]:
    """The words and initials of ``name``; dots, hyphens and spaces separate them."""
    return [part for part in _SEPARATORS.split(name) if part]


def _are_initials(part: str, plain: str, *, shouting: bool) -> bool:
    if len(plain) == 1:
        return True
    if len(plain) > MAX_INITIALS or not part.isupper():
        return False
    if not shouting or not _VOWELS & set(plain):
        return True
    # "AK SHARMA" but not "AJU SHARMA" or "DE SHARMA": here the capitals say nothing.
    return len(plain) == 2 and plain[1] not in _VOWELS


def known_spelling(part: str, *, shouting: bool = False) -> str | None:
    """The Devanagari spelling of one part, or None if only a model can tell.

    ``shouting`` says that the whole name is written in capitals.
    """
    if not has_latin(part):
        return part
    plain = _plain(part)
    if plain in COMMON_NAMES:
        return COMMON_NAMES[plain]
    if _are_initials(part, plain, shouting=shouting):
        return " ".join(LETTER_NAMES[letter] for letter in plain)
    return None


def is_shouting(name: str) -> bool:
    """True if every word of two or more letters is in capitals: capitals then mean nothing."""
    words = [part for part in name_parts(name) if len(_plain(part)) > 1]
    return bool(words) and all(word.isupper() for word in words)


def sounds_like(part: str, spelling: str) -> bool:
    """True if ``spelling`` is Devanagari only and has the consonants of ``part``."""
    letters = [char for char in spelling if not char.isspace()]
    if not letters or not all("\u0900" <= char <= "\u097f" for char in letters):
        return False
    said = "".join(letters)
    # English writes ड़ and ढ़ as "r" or "d" ("Arora", "Rathod").
    rolled = unicodedata.normalize("NFD", said).replace("ड\u093c", "र").replace("ढ\u093c", "र")
    return max(closeness(part, said), closeness(part, rolled)) >= MIN_SOUND_MATCH
