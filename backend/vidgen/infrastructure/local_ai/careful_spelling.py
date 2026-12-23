"""Spells names with the hand-written rules first and asks the language model only for the rest."""

from __future__ import annotations

import logging
from collections.abc import Callable

from vidgen.domain.name_spelling import is_shouting, known_spelling, name_parts, sounds_like
from vidgen.ports import Transliterator

logger = logging.getLogger(__name__)

RULES_SCRIPT = "devanagari"
MODEL_SH = "स्ह"  # the model's usual mistake for "sh"; no Hindi name is written like this


class CarefulTransliterator:
    """``Transliterator`` port around a model.

    A name made of initials and common names never loads the model. If the model's answer for a
    part does not sound like it, there is no suggestion at all: an empty box is noticed, a wrong
    spelling is not.
    """

    def __init__(self, model: Transliterator, make_room: Callable[[], None] | None = None) -> None:
        self._model = model
        self._make_room = make_room  # unload other models, just before this one is needed
        self._has_room = False

    def with_room(self, make_room: Callable[[], None]) -> CarefulTransliterator:
        """The same speller, which calls ``make_room`` once before it loads the model."""
        return CarefulTransliterator(self._model, make_room)

    def transliterate(self, text: str, target_script: str) -> str:
        """``text`` in ``target_script``, or "" when no trustworthy spelling was found."""
        if target_script.casefold() != RULES_SCRIPT:
            return self._from_model(text, target_script)
        shouting = is_shouting(text)
        spelled = []
        for part in name_parts(text):
            answer = known_spelling(part, shouting=shouting)
            if answer is None:
                answer = self._ask(part, target_script)
            if not answer:
                return ""
            spelled.append(answer)
        return " ".join(spelled)

    def _ask(self, part: str, target_script: str) -> str:
        # Capitals make the model read letters one by one.
        answer = self._from_model(part.title(), target_script).strip()
        answer = answer.replace(MODEL_SH, "श")
        if "chh" in part.casefold() and "छ" not in answer:
            answer = answer.replace("च", "छ", 1)  # measured: Chhikara became चिकरा
        if sounds_like(part, answer):
            return answer
        logger.warning("a suggested spelling did not sound like the name")  # never the name (C5)
        return ""

    def _from_model(self, text: str, target_script: str) -> str:
        if self._make_room is not None and not self._has_room:
            self._make_room()
            self._has_room = True
        return self._model.transliterate(text, target_script)

    def release(self) -> None:
        """Unload the model, if it was needed at all."""
        self._has_room = False
        release = getattr(self._model, "release", None)
        if callable(release):
            release()
