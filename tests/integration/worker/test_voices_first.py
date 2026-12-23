"""The row pipeline with voices first, on the real row store."""

from __future__ import annotations

from tests.integration.worker.conftest import WorldFactory
from vidgen.services.speech_cache import VoicesFirst, speech_folder

PEOPLE = (("Asha Verma", "A1"), ("Ravi Kumar", "A2"), ("Meena Rao", "A3"))


def with_voices_first(world):  # type: ignore[no-untyped-def]
    world.renderer._speech = VoicesFirst(
        storage=world.storage,
        store=world.renderer._store,
        voice=world.voice,
        suffix="",
    )
    return world


def render(world, number: int):  # type: ignore[no-untyped-def]
    return world.renderer.render(world.batch_id, world.rows[number])


def test_all_names_are_spoken_before_the_first_lip_sync(make_world: WorldFactory) -> None:
    world = with_voices_first(make_world(PEOPLE))
    for number in (2, 3, 4):
        render(world, number)
    assert world.order[:4] == ["tts", "tts", "tts", "lipsync"]
    assert world.order.count("tts") == 3
    assert set(world.statuses().values()) == {"COMPLETED"}


def test_no_speech_is_left_when_the_batch_is_done(make_world: WorldFactory) -> None:
    world = with_voices_first(make_world(PEOPLE))
    render(world, 2)
    assert len([k for k in world.storage.files if k.startswith("speech/")]) == 2
    render(world, 3)
    assert len([k for k in world.storage.files if k.startswith("speech/")]) == 1
    render(world, 4)
    assert not world.storage.folder_exists(speech_folder(world.batch_id))


def test_a_preview_keeps_only_its_own_speech(make_world: WorldFactory) -> None:
    world = with_voices_first(make_world(PEOPLE))
    world.renderer.render_preview(world.batch_id, world.rows[2])
    assert world.order.count("tts") == 1
    assert len([k for k in world.storage.files if k.startswith("speech/")]) == 1
