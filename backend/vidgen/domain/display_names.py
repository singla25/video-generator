"""Rules for the names a user gives to templates and batches. Pure, stdlib only."""

from __future__ import annotations

import unicodedata
from collections.abc import Iterable
from itertools import count

MAX_DISPLAY_NAME_CHARS = 60
MAX_BATCH_TITLE_CHARS = 80
SUGGESTION_COUNT = 3


def clean_name(raw: str) -> str:
    """NFC text with trimmed ends and single spaces between words."""
    return " ".join(unicodedata.normalize("NFC", raw).split())


def usable_name(name: str, max_chars: int) -> bool:
    """True if a cleaned name is not empty, fits, and has no control characters."""
    return 0 < len(name) <= max_chars and not any(unicodedata.category(c) == "Cc" for c in name)


def name_key(name: str) -> str:
    """Comparison key: two names are the same if their keys are equal."""
    return clean_name(name).casefold()


def suggest_names(name: str, taken: Iterable[str]) -> list[str]:
    """Free variations of ``name`` ("Rahul 2", "Rahul 3", ...) that still fit."""
    used = {name_key(other) for other in taken}
    found: list[str] = []
    for number in count(2):
        suffix = f" {number}"
        candidate = name[: MAX_DISPLAY_NAME_CHARS - len(suffix)].rstrip() + suffix
        if name_key(candidate) not in used:
            found.append(candidate)
        if len(found) == SUGGESTION_COUNT:
            break
    return found
