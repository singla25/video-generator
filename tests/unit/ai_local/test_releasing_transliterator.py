"""The web server must not keep the spelling model loaded between previews."""

from __future__ import annotations

import pytest

from vidgen.infrastructure.local_ai.releasing import ReleasingTransliterator


class Model:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.releases = 0
        self.fail = False

    def transliterate(self, text: str, target_script: str) -> str:
        self.calls.append(text)
        if self.fail:
            raise RuntimeError("boom")
        return f"{text}:{target_script}"

    def release(self) -> None:
        self.releases += 1


def test_the_model_is_released_after_an_answer() -> None:
    model = Model()
    assert ReleasingTransliterator(model).transliterate("Asha", "Devanagari") == "Asha:Devanagari"
    assert model.releases == 1


def test_a_repeated_question_does_not_load_the_model_again() -> None:
    """The preview is polled, so the same name is asked many times."""
    model = Model()
    wrapped = ReleasingTransliterator(model)
    for _ in range(3):
        wrapped.transliterate("Asha", "Devanagari")
    assert model.calls == ["Asha"]
    assert model.releases == 1


def test_a_failure_still_releases_and_is_not_remembered() -> None:
    model = Model()
    model.fail = True
    wrapped = ReleasingTransliterator(model)
    with pytest.raises(RuntimeError):
        wrapped.transliterate("Asha", "Devanagari")
    model.fail = False
    assert wrapped.transliterate("Asha", "Devanagari") == "Asha:Devanagari"
    assert model.releases == 2


def test_the_memory_of_answers_is_bounded() -> None:
    model = Model()
    wrapped = ReleasingTransliterator(model, keep=2)
    for name in ("a", "b", "c", "a"):
        wrapped.transliterate(name, "Devanagari")
    assert model.calls == ["a", "b", "c", "a"]


def test_a_model_without_release_is_fine() -> None:
    class Plain:
        def transliterate(self, text: str, target_script: str) -> str:
            return text

    assert ReleasingTransliterator(Plain()).transliterate("x", "Devanagari") == "x"
