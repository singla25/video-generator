"""Voices first: every waiting name is spoken before the lip sync needs the memory."""

from __future__ import annotations

import logging
import wave
from pathlib import Path
from uuid import UUID, uuid4

import pytest

from tests.fixtures.doubles import InMemoryStorage
from tests.fixtures.pipeline_fakes import FakeVoice
from vidgen.ports.rows import WaitingSpeaker
from vidgen.services.speech_cache import VoicesFirst, speech_folder

BATCH, ROW = uuid4(), uuid4()
TEMPLATE_KEY = "templates/t/video.mp4"


class Waiting:
    """The row store's view of the rows still waiting."""

    def __init__(self, *names: str) -> None:
        self.rows = [WaitingSpeaker(uuid4(), name, None) for name in names]
        self.limits: list[int] = []

    def waiting_speakers(
        self, batch_id: UUID, limit: int, only: object = None
    ) -> list[WaitingSpeaker]:
        self.limits.append(limit)
        return self.rows[:limit]

    def preview_job(self, batch_id: UUID, row_id: UUID) -> None:
        return None


def build(storage: InMemoryStorage, waiting: Waiting, voice: FakeVoice, events: list[str]):
    return VoicesFirst(
        storage=storage,
        store=waiting,
        voice=voice,
        suffix="ji",
        before=lambda: events.append("unload lip sync"),
        after=lambda: events.append("unload voice"),
        page=3,
    )


@pytest.fixture
def sample(tmp_path: Path) -> Path:
    path = tmp_path / "template.mp4"
    path.write_bytes(b"v")
    return path


def speak(cache: VoicesFirst, sample: Path, out: Path, text: str = "Asha ji") -> float:
    return cache.speech_for(BATCH, ROW, TEMPLATE_KEY, text, sample, out)


def test_the_first_row_speaks_every_waiting_name_then_unloads_the_voice(
    tmp_path: Path, sample: Path
) -> None:
    storage, voice, events = InMemoryStorage(), FakeVoice(), []
    cache = build(storage, Waiting("Ravi", "Meena"), voice, events)
    seconds = speak(cache, sample, tmp_path / "a.wav")
    assert seconds == pytest.approx(0.6)
    assert voice.texts == ["Asha ji", "Ravi ji", "Meena ji"]
    assert events == ["unload lip sync", "unload voice"]
    assert len(storage.files) == 3


def test_a_prepared_name_is_read_back_without_the_voice_model(tmp_path: Path, sample: Path) -> None:
    storage, voice, events = InMemoryStorage(), FakeVoice(), []
    cache = build(storage, Waiting(), voice, events)
    speak(cache, sample, tmp_path / "a.wav")
    events.clear()
    out = tmp_path / "b.wav"
    assert speak(cache, sample, out) == pytest.approx(0.6)
    with wave.open(str(out)) as handle:
        assert handle.getnframes() > 0
    assert voice.texts == ["Asha ji"]
    assert events == []


def test_a_lone_row_does_not_unload_the_lip_sync(tmp_path: Path, sample: Path) -> None:
    events: list[str] = []
    speak(build(InMemoryStorage(), Waiting(), FakeVoice(), events), sample, tmp_path / "a.wav")
    assert events == ["unload voice"]


def test_a_changed_name_is_spoken_again(tmp_path: Path, sample: Path) -> None:
    voice = FakeVoice()
    cache = build(InMemoryStorage(), Waiting(), voice, [])
    speak(cache, sample, tmp_path / "a.wav", "Asha ji")
    speak(cache, sample, tmp_path / "b.wav", "Aasha ji")
    assert voice.texts == ["Asha ji", "Aasha ji"]


def test_a_pass_is_limited_to_one_page(tmp_path: Path, sample: Path) -> None:
    """A pass runs inside one row job, which has a time limit."""
    waiting, voice = Waiting("a", "b", "c", "d", "e"), FakeVoice()
    speak(build(InMemoryStorage(), waiting, voice, []), sample, tmp_path / "a.wav")
    assert waiting.limits == [3]
    assert len(voice.texts) == 4


def test_one_failing_name_does_not_stop_the_others_and_is_not_logged(
    tmp_path: Path, sample: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    voice, storage = FakeVoice(), InMemoryStorage()
    voice.errors = [None, RuntimeError("Ravi broke"), None]
    cache = build(storage, Waiting("Ravi", "Meena"), voice, [])
    speak(cache, sample, tmp_path / "a.wav")
    assert len(storage.files) == 2
    assert "Ravi" not in caplog.text


def test_silent_or_empty_speech_is_not_kept(tmp_path: Path, sample: Path) -> None:
    voice, storage = FakeVoice(), InMemoryStorage()
    voice.amplitude = 0.0
    speak(build(storage, Waiting("Ravi"), voice, []), sample, tmp_path / "a.wav")
    assert storage.files == {}


def test_forget_batch_removes_the_audio(tmp_path: Path, sample: Path) -> None:
    storage = InMemoryStorage()
    cache = build(storage, Waiting("Ravi"), FakeVoice(), [])
    speak(cache, sample, tmp_path / "a.wav")
    assert len(storage.files) == 2
    cache.forget_batch(BATCH)
    assert not storage.folder_exists(speech_folder(BATCH))


def test_delete_speech_folder_removes_only_its_own_audio(tmp_path: Path) -> None:
    import io

    from vidgen.infrastructure.storage.local import InvalidStorageKeyError, LocalStorage

    storage = LocalStorage(tmp_path)
    gone = storage.write("speech/a/x.wav", io.BytesIO(b"x"))
    kept = storage.write("speech/b/x.wav", io.BytesIO(b"x"))
    storage.delete_speech_folder("speech/a")
    storage.delete_speech_folder("speech/a")  # a second time is fine
    assert [storage.exists(gone), storage.exists(kept)] == [False, True]
    for bad in ("", ".", "..", "/etc", "speech/../.."):
        with pytest.raises(InvalidStorageKeyError):
            storage.delete_speech_folder(bad)


def test_delete_speech_folder_keeps_anything_that_is_not_audio(tmp_path: Path) -> None:
    import io

    from vidgen.infrastructure.storage.local import LocalStorage, StorageError

    storage = LocalStorage(tmp_path)
    other = storage.write("speech/a/video.mp4", io.BytesIO(b"x"))
    with pytest.raises(StorageError):
        storage.delete_speech_folder("speech/a")
    assert storage.exists(other)
