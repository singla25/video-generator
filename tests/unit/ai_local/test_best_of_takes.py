"""Several takes of a name are spoken and the one that is heard best is kept."""

from __future__ import annotations

import contextlib
import json
import logging
import wave
from pathlib import Path

import pytest

from tests.unit.ai_local.conftest import make_settings, write_wav
from vidgen.domain.values import Word
from vidgen.infrastructure.local_ai.factory import build_ai_adapters
from vidgen.infrastructure.local_ai.takes import BestOfTakes
from vidgen.infrastructure.local_ai.tts import ChatterboxVoiceCloner
from vidgen.logging import JsonFormatter
from vidgen.ports.warmup import Warmable

NAME = "राहुल"
SUFFIX = "जी"
TEXT = f"{NAME} {SUFFIX}"
Heard = list[tuple[str, float]] | Exception


class Voice:
    """Take n lasts n/10 s, so a test can tell which one was kept."""

    def __init__(
        self,
        fails: tuple[int, ...] = (),
        empty: tuple[int, ...] = (),
        lasts: tuple[float, ...] = (0.1, 0.2, 0.3),
    ) -> None:
        self.lasts = lasts
        self.calls = 0
        self.released = 0
        self.warmed = 0
        self.fails, self.empty = fails, empty

    def synthesize(self, text: str, voice_sample: Path, out: Path) -> float:
        self.calls += 1
        if self.calls in self.fails:
            raise RuntimeError(f"voice died saying {text}")
        seconds = self.lasts[self.calls - 1]
        write_wav(out, seconds)
        return 0.0 if self.calls in self.empty else seconds

    def warm_up(self) -> None:
        self.warmed += 1

    def release(self) -> None:
        self.released += 1


class Ears:
    """Speech-to-text double: what is heard in each take, in order."""

    def __init__(self, *heard: Heard) -> None:
        self.heard = list(heard)
        self.hints: list[str | None] = []
        self.released = 0

    def transcribe(self, audio: Path, hint: str | None = None) -> list[Word]:
        self.hints.append(hint)
        answer = self.heard.pop(0)
        if isinstance(answer, Exception):
            raise answer
        return [Word(text, 0.0, 0.1, confidence) for text, confidence in answer]

    def release(self) -> None:
        self.released += 1


def speak(voice: Voice, ears: Ears, tmp_path: Path, text: str = TEXT, takes: int = 3) -> int:
    """Run it; returns the number of the take that was kept."""
    out = tmp_path / "speech.wav"
    chooser = BestOfTakes(voice, ears, takes=takes, suffix=SUFFIX)
    seconds = chooser.synthesize(text, tmp_path / "ref.wav", out)
    with wave.open(str(out), "rb") as handle:
        assert handle.getnframes() / handle.getframerate() == pytest.approx(seconds)
    assert [p.name for p in tmp_path.iterdir()] == ["speech.wav"]  # no take is left behind
    return round(seconds * 10)


# ---- positive ---------------------------------------------------------------------------


def test_the_take_closest_to_the_name_is_kept(tmp_path: Path) -> None:
    ears = Ears([("रहू", 0.9), ("जी", 0.9)], [("राहुल", 0.6), ("जी", 0.9)], [("आबिर", 0.99)])
    assert speak(Voice(), ears, tmp_path) == 2


def test_equally_close_takes_are_ranked_by_how_sure_the_listener_is(tmp_path: Path) -> None:
    ears = Ears([("राहुल", 0.3)], [("राहुल", 0.4)], [("Rahul", 0.5)])
    assert speak(Voice(), ears, tmp_path) == 3


def test_the_first_take_wins_a_tie(tmp_path: Path) -> None:
    ears = Ears(*[[("राहुल", 0.8)]] * 3)
    assert speak(Voice(), ears, tmp_path) == 1


def test_the_listener_is_never_told_the_name(tmp_path: Path) -> None:
    ears = Ears(*[[("राहुल", 0.5)]] * 3)
    speak(Voice(), ears, tmp_path)
    assert ears.hints == [None, None, None]


def test_the_honorific_does_not_count_as_the_name(tmp_path: Path) -> None:
    ears = Ears([("जी", 1.0)], [("राहुल", 0.4)], [("जी", 1.0)])
    assert speak(Voice(), ears, tmp_path) == 2


def test_a_take_heard_exactly_and_surely_ends_the_tries(tmp_path: Path) -> None:
    voice = Voice()
    assert speak(voice, Ears([("राहुल", 0.5)], [("राहुल", 0.6), ("जी", 0.6)]), tmp_path) == 2
    assert voice.calls == 2


def test_a_wrong_vowel_neither_ends_the_tries_nor_wins(tmp_path: Path) -> None:
    """The consonants of रहूल are right, so the closeness is full; the name is still wrong."""
    voice = Voice()
    ears = Ears([("रहूल", 0.95)], [("राहुल", 0.5)], [("रहूल", 0.9)])
    assert speak(voice, ears, tmp_path) == 2
    assert voice.calls == 3


@pytest.mark.parametrize("heard", ["राहुलजी", "राहुल जी।", " राहुल "])
def test_spaces_and_punctuation_do_not_matter(tmp_path: Path, heard: str) -> None:
    voice = Voice()
    assert speak(voice, Ears([(heard, 0.9)]), tmp_path) == 1
    assert voice.calls == 1


def test_a_take_with_extra_sounds_is_not_clear_enough_to_stop(tmp_path: Path) -> None:
    voice = Voice()
    extra = [("राहुल", 0.9), ("जी", 0.9), ("हाँ", 0.9)]
    speak(voice, Ears(extra, extra, extra), tmp_path)
    assert voice.calls == 3


def test_a_take_that_goes_on_long_after_the_name_is_passed_over(tmp_path: Path) -> None:
    """The name is heard surely, but noise follows it: it would not fit into the video."""
    voice = Voice(lasts=(4.0, 1.0, 1.1))
    ears = Ears([("राहुल", 0.99)], [("राहुल", 0.5)], [("राहुल", 0.6)])
    assert speak(voice, ears, tmp_path) == 11
    assert voice.calls == 3


# ---- negative ---------------------------------------------------------------------------


def test_a_take_that_fails_is_skipped(tmp_path: Path) -> None:
    ears = Ears([("राहुल", 0.8)], [("राहुल", 0.7)])
    assert speak(Voice(fails=(1,)), ears, tmp_path) == 2


def test_an_empty_take_is_skipped(tmp_path: Path) -> None:
    ears = Ears([("राहुल", 0.4)], [("राहुल", 0.5)])
    assert speak(Voice(empty=(1,)), ears, tmp_path) == 3


def test_when_every_take_fails_the_error_is_raised_and_nothing_is_written(tmp_path: Path) -> None:
    out = tmp_path / "speech.wav"
    with pytest.raises(RuntimeError):
        BestOfTakes(Voice(fails=(1, 2, 3)), Ears(), takes=3, suffix=SUFFIX).synthesize(
            TEXT, tmp_path / "ref.wav", out
        )
    assert list(tmp_path.iterdir()) == []


def test_when_every_take_is_empty_zero_seconds_are_reported(tmp_path: Path) -> None:
    chooser = BestOfTakes(Voice(empty=(1, 2, 3)), Ears(), takes=3, suffix=SUFFIX)
    assert chooser.synthesize(TEXT, tmp_path / "ref.wav", tmp_path / "speech.wav") == 0.0


def test_a_listener_that_fails_never_fails_the_row(tmp_path: Path) -> None:
    ears = Ears(*[RuntimeError("no whisper")] * 3)
    assert speak(Voice(), ears, tmp_path) == 1


def test_a_take_that_was_heard_beats_one_the_listener_failed_on(tmp_path: Path) -> None:
    ears = Ears(RuntimeError("x"), [("राहुल", 0.3)], RuntimeError("x"))
    assert speak(Voice(), ears, tmp_path) == 2


# ---- edge -------------------------------------------------------------------------------


def test_silence_in_every_take_keeps_the_first(tmp_path: Path) -> None:
    assert speak(Voice(), Ears([], [], []), tmp_path) == 1


def test_without_a_suffix_the_whole_text_is_the_name(tmp_path: Path) -> None:
    out = tmp_path / "speech.wav"
    ears = Ears([("आशा", 0.9)], [("आशा", 0.9), ("वर्मा", 0.9)])
    chooser = BestOfTakes(Voice(), ears, takes=2, suffix="")
    assert chooser.synthesize("Asha Verma", tmp_path / "ref.wav", out) == pytest.approx(0.2)


def test_the_log_never_holds_the_name(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    ears = Ears([("राहुल", 0.8)], RuntimeError(f"cannot read {NAME}"))
    with caplog.at_level(logging.DEBUG):
        speak(Voice(fails=(3,)), ears, tmp_path)
    assert caplog.records
    for record in caplog.records:
        assert NAME not in str(record.__dict__)


@pytest.mark.parametrize("takes", [0, -1])
def test_at_least_one_take_is_needed(takes: int) -> None:
    with pytest.raises(ValueError):
        BestOfTakes(Voice(), Ears(), takes=takes, suffix="")


def test_memory_is_given_back_after_the_choice_even_when_every_take_fails(tmp_path: Path) -> None:
    tidied: list[bool] = []
    for voice in (Voice(), Voice(fails=(1, 2, 3))):
        ears = Ears([("राहुल", 0.9)])
        chooser = BestOfTakes(voice, ears, takes=3, suffix=SUFFIX, tidy=lambda: tidied.append(True))
        with contextlib.suppress(RuntimeError):
            chooser.synthesize(TEXT, tmp_path / "ref.wav", tmp_path / "speech.wav")
    assert tidied == [True, True]


def test_the_scores_survive_the_json_log(tmp_path: Path, caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.INFO):
        speak(Voice(), Ears([("राहुल", 0.75)]), tmp_path)
    lines = [json.loads(JsonFormatter().format(record))["message"] for record in caplog.records]
    assert lines == [
        "voice take 1 scored: closeness 1.00, exact 1, confidence 0.75, 0.10 s, clear 1"
    ]


# ---- models and wiring ------------------------------------------------------------------


def test_releasing_frees_the_voice_and_the_listener() -> None:
    voice, ears = Voice(), Ears()
    chooser = BestOfTakes(voice, ears, takes=3, suffix=SUFFIX)
    chooser.release()
    assert (voice.released, ears.released) == (1, 1)
    assert isinstance(chooser, Warmable)
    chooser.warm_up()
    assert voice.warmed == 1  # the listener is warmed up as an adapter of its own


def test_local_mode_makes_three_takes_unless_told_otherwise(tmp_path: Path) -> None:
    assert make_settings(tmp_path).voice_takes == 3
    many = build_ai_adapters(make_settings(tmp_path, ai_mode="local"))
    assert isinstance(many.voice, BestOfTakes)
    many.voice._tidy()  # unloads the listener without failing when nothing is loaded
    one = build_ai_adapters(make_settings(tmp_path, ai_mode="local", voice_takes=1))
    assert isinstance(one.voice, ChatterboxVoiceCloner)
