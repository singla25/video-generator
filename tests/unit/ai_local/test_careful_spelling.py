"""The language model is asked only for parts the rules do not know, and is not believed blindly."""

from __future__ import annotations

import logging
from dataclasses import replace
from pathlib import Path

import pytest

from tests.fixtures.spelling_fakes import FakeTransliterator
from tests.unit.ai_local.conftest import make_settings
from vidgen.infrastructure.local_ai.careful_spelling import CarefulTransliterator
from vidgen.infrastructure.local_ai.factory import build_ai_adapters
from vidgen.worker.model_memory import spelling_model


def spell(name: str, model: FakeTransliterator, script: str = "devanagari") -> str:
    return CarefulTransliterator(model).transliterate(name, script)


def test_initials_and_common_names_never_load_the_model() -> None:
    model = FakeTransliterator()
    assert spell("S. K. Iyer", model) == "एस के अय्यर"
    assert spell("Aditya Sharma", model) == "आदित्य शर्मा"
    assert model.calls == []


def test_only_the_unknown_part_is_asked_for() -> None:
    model = FakeTransliterator({"Kadian": "कादियान"})
    assert spell("SURENDER KADIAN", model) == "सुरेंदर कादियान"
    assert model.calls == [("Kadian", "devanagari")]


def test_the_usual_mistake_for_sh_is_repaired() -> None:
    assert spell("Mahesha", FakeTransliterator({"Mahesha": "महेस्हा"})) == "महेशा"


@pytest.mark.parametrize("answer", ["चिपा", "छिपा"])
def test_chh_is_never_spelled_as_a_plain_ch(answer: str) -> None:
    assert spell("Chhipa", FakeTransliterator({"Chhipa": answer})) == "छिपा"


@pytest.mark.parametrize("answer", ["जयंत", "Kadian", "", "का8"])
def test_an_answer_that_does_not_sound_like_the_name_gives_no_suggestion(answer: str) -> None:
    assert spell("Surender Kadian", FakeTransliterator({"Kadian": answer})) == ""


@pytest.mark.parametrize("name", ["", "  ", "---", "."])
def test_nothing_to_spell(name: str) -> None:
    model = FakeTransliterator()
    assert spell(name, model) == ""
    assert model.calls == []


def test_another_script_goes_straight_to_the_model() -> None:
    model = FakeTransliterator({"Aditya": "ਆਦਿਤਿਆ"})
    assert spell("Aditya", model, "gurmukhi") == "ਆਦਿਤਿਆ"


def test_the_log_never_holds_the_name(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG):
        spell("Kadian", FakeTransliterator({"Kadian": "जयंत"}))
    assert caplog.records
    for record in caplog.records:
        assert "adian" not in str(record.__dict__)
        assert "जयंत" not in str(record.__dict__)


def test_other_models_are_unloaded_once_and_only_if_the_model_is_needed() -> None:
    unloaded: list[bool] = []
    model = FakeTransliterator({"Kadian": "कादियान", "Dighal": "डिघल"})
    speller = CarefulTransliterator(model).with_room(lambda: unloaded.append(True))
    assert speller.transliterate("Rahul Verma", "devanagari") == "राहुल वर्मा"
    assert unloaded == []
    assert speller.transliterate("Kadian Dighal", "devanagari") == "कादियान डिघल"
    assert unloaded == [True]
    speller.release()  # other models may load again after this
    speller.transliterate("Kadian", "devanagari")
    assert unloaded == [True, True]


def test_the_worker_unloads_the_voice_only_for_a_name_that_needs_the_model(tmp_path: Path) -> None:
    released: list[str] = []

    class Loaded:
        def release(self) -> None:
            released.append("released")

    ai = replace(
        build_ai_adapters(make_settings(tmp_path, ai_mode="local")),
        transliterator=CarefulTransliterator(FakeTransliterator({"Kadian": "कादियान"})),
        voice=Loaded(),
        lipsync=Loaded(),
    )
    speller = spelling_model(ai)
    speller.transliterate("Rahul", "devanagari")
    assert released == []
    speller.transliterate("Kadian", "devanagari")
    assert released == ["released"] * 2


def test_releasing_unloads_the_model_and_local_mode_uses_the_rules(tmp_path: Path) -> None:
    model = FakeTransliterator()
    CarefulTransliterator(model).release()
    assert model.released == 1
    adapters = build_ai_adapters(make_settings(tmp_path, ai_mode="local"))
    # No weights in this folder: a common name works because the model is not touched.
    assert adapters.transliterator.transliterate("Rahul Verma", "devanagari") == "राहुल वर्मा"
