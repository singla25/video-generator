"""The preview row is spelled in the worker, so the web server never needs the spelling model."""

from __future__ import annotations

import logging
from uuid import uuid4

import pytest

from vidgen.ports.rows import MissingSpelling, RowJob, TemplateInfo
from vidgen.services.preview_spelling import PreviewSpeller
from vidgen.services.spelling_filler import SpellingFiller

NAME, HINDI = "Asha Canary", "आशा"


class Store:
    def __init__(self, stored: bool = True) -> None:
        self.stored, self.saved = stored, []

    def set_spoken_name(self, row_id, spoken):  # type: ignore[no-untyped-def]
        self.saved.append(spoken)
        return self.stored


class Model:
    def __init__(self, events: list[str], answer: str = HINDI, error: bool = False) -> None:
        self.events, self.answer, self.error = events, answer, error

    def transliterate(self, text: str, target_script: str) -> str:
        self.events.append("spell")
        if self.error:
            raise RuntimeError(f"{text} broke")
        return self.answer

    def release(self) -> None:
        self.events.append("release")


def job(spoken: str | None = None) -> RowJob:
    template = TemplateInfo("t.mp4", 100, 100, (0.0, 1.0), True, True)
    return RowJob(uuid4(), uuid4(), 2, NAME, spoken, "A1", 0, None, "f", template)


def speller(store: Store, model: Model, events: list[str]) -> PreviewSpeller:
    return PreviewSpeller(store, model, "devanagari", lambda: events.append("room"))


def test_a_missing_spelling_is_made_and_stored_then_the_model_is_released() -> None:
    events: list[str] = []
    store = Store()
    result = speller(store, Model(events), events)(job())
    assert result.spoken_name == HINDI
    assert store.saved == [HINDI]
    assert events == ["room", "spell", "release"]


def test_an_existing_spelling_needs_no_model() -> None:
    events: list[str] = []
    result = speller(Store(), Model(events), events)(job("कविता"))
    assert result.spoken_name == "कविता"
    assert events == []


@pytest.mark.parametrize("answer", ["", "   "])
def test_a_blank_answer_leaves_the_row_alone(answer: str) -> None:
    events: list[str] = []
    store = Store()
    assert speller(store, Model(events, answer), events)(job()).spoken_name is None
    assert store.saved == []


def test_a_failing_model_never_fails_the_preview_or_logs_the_name(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG)
    events: list[str] = []
    result = speller(Store(), Model(events, error=True), events)(job())
    assert result.spoken_name is None
    assert events[-1] == "release"
    assert "Canary" not in caplog.text


def test_a_spelling_the_row_did_not_accept_is_not_spoken() -> None:
    events: list[str] = []
    assert speller(Store(stored=False), Model(events), events)(job()).spoken_name is None


@pytest.mark.parametrize(("pages", "rooms"), [([], 0), (["one", "two"], 1)])
def test_the_batch_spelling_job_makes_room_only_when_there_is_work(
    pages: list[str], rooms: int
) -> None:
    events: list[str] = []
    queued = [[MissingSpelling(uuid4(), n, name)] for n, name in enumerate(pages, 1)]

    class Missing(Store):
        def rows_missing_spoken_name(self, batch_id, after, limit):  # type: ignore[no-untyped-def]
            return queued.pop(0) if queued else []

    filler = SpellingFiller(Missing(), Model(events), make_room=lambda: events.append("room"))
    filler.fill_missing(uuid4())
    assert events.count("room") == rooms
    assert events[:1] == (["room"] if rooms else ["release"])
