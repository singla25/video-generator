"""Turns a transcript into the slot of a template: the name and the suffix spoken after it."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, replace

from vidgen.domain.codes import FailureCode
from vidgen.domain.name_match import NameMatch, select_name_slot
from vidgen.domain.slot_match import padded_end, through_suffix
from vidgen.domain.values import Word
from vidgen.ports import TemplateRecord

SLOT_AUTO = "AUTO"


@dataclass(frozen=True)
class SlotSearch:
    """Finds the name word with the configured thresholds."""

    confidence_threshold: float
    closeness_threshold: float
    spoken_suffix: str = ""  # what the voice says after every name (DD-39)

    def find(self, words: Sequence[Word], name: str, duration_s: float) -> NameMatch:
        """The best match, its end moved to where the slot must end; or the near misses."""
        match = select_name_slot(
            words,
            name,
            confidence_threshold=self.confidence_threshold,
            closeness_threshold=self.closeness_threshold,
        )
        if match.found is not None:
            last = self._last_word(match.found, words)
            end_s = padded_end(last, words, duration_s)
            return replace(match, found=replace(match.found, end_s=end_s))
        near = tuple(
            replace(c, word=replace(c.word, end_s=self._last_word(c.word, words).end_s))
            for c in match.candidates
        )
        return replace(match, candidates=near)

    def _last_word(self, name: Word, words: Sequence[Word]) -> Word:
        return through_suffix(name, words, self.spoken_suffix)


def store_match(template: TemplateRecord, match: NameMatch) -> None:
    """Write the found slot, or that there is none, into the template record."""
    found = match.found
    if found is None:
        template.slot_start_s = template.slot_end_s = None
        template.slot_source = template.slot_confidence = None
        template.slot_error = FailureCode.SLOT_NOT_FOUND.value
        return
    template.slot_start_s, template.slot_end_s = found.start_s, found.end_s
    template.slot_source = SLOT_AUTO
    template.slot_confidence = found.confidence
    template.slot_error = None
