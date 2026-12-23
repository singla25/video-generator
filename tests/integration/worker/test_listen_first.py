"""The voice job on the real row store: what a person heard is what the video says."""

from __future__ import annotations

from uuid import uuid4

import pytest
from dramatiq.brokers.stub import StubBroker
from sqlalchemy import Engine

from tests.integration.api.batch_helpers import set_rows
from tests.integration.worker.conftest import WorldFactory
from vidgen.infrastructure.queue.dramatiq_queue import DramatiqJobQueue
from vidgen.services.speech_cache import VoicesFirst
from vidgen.worker.actors import WorkerConfig, register_actors

PEOPLE = (("Asha Verma", "A1"), ("Ravi Kumar", "A2"), ("Meena Rao", "A3"))


@pytest.fixture
def world(make_world: WorldFactory):  # type: ignore[no-untyped-def]
    world = make_world(PEOPLE)
    world.events = []
    world.renderer._speech = VoicesFirst(
        storage=world.storage,
        store=world.renderer._store,
        voice=world.voice,
        suffix="",
        before=lambda: world.events.append("lip sync out"),
        after=lambda: world.events.append("voice out"),
        ahead=False,
    )
    return world


def kept(world) -> list[str]:  # type: ignore[no-untyped-def]
    return [key for key in world.storage.files if key.startswith("speech/")]


def test_the_render_uses_the_audio_that_was_heard(world) -> None:  # type: ignore[no-untyped-def]
    speech = world.renderer.speech
    speech.speak_rows(world.batch_id, [world.rows[3], world.rows[4]])
    assert world.voice.texts == ["Ravi Kumar", "Meena Rao"]
    assert len(kept(world)) == 2
    assert world.events == ["lip sync out", "voice out"]
    world.renderer.render(world.batch_id, world.rows[3])
    assert world.voice.texts == ["Ravi Kumar", "Meena Rao"]  # not spoken again
    assert len(kept(world)) == 1


def test_a_row_nobody_listened_to_is_spoken_when_rendered(world) -> None:  # type: ignore[no-untyped-def]
    world.renderer.render(world.batch_id, world.rows[2])
    assert world.voice.texts == ["Asha Verma"]
    assert kept(world) == []  # nothing is prepared ahead or left behind


def test_asking_twice_speaks_once(world) -> None:  # type: ignore[no-untyped-def]
    for _ in range(2):
        world.renderer.speech.speak_rows(world.batch_id, [world.rows[3]])
    assert world.voice.texts == ["Ravi Kumar"]


def test_a_finished_or_unknown_row_is_not_spoken(world, db: Engine) -> None:  # type: ignore[no-untyped-def]
    set_rows(db, str(world.batch_id), [3], status="COMPLETED")
    world.renderer.speech.speak_rows(world.batch_id, [world.rows[3], uuid4()])
    world.renderer.speech.speak_rows(world.batch_id, [])
    assert world.voice.texts == []
    assert world.events == []


def test_one_failing_name_does_not_stop_the_others(world) -> None:  # type: ignore[no-untyped-def]
    world.voice.errors = [RuntimeError("x"), None]
    world.renderer.speech.speak_rows(world.batch_id, [world.rows[3], world.rows[4]])
    assert len(kept(world)) == 1
    assert world.events[-1] == "voice out"


def test_the_video_of_the_preview_row_says_what_the_preview_said(world) -> None:  # type: ignore[no-untyped-def]
    world.renderer.render_preview(world.batch_id, world.rows[2])
    assert len(kept(world)) == 1
    world.renderer.render(world.batch_id, world.rows[2])
    assert world.voice.texts == ["Asha Verma"]  # spoken once, for the preview
    assert kept(world) == []


def test_a_new_preview_is_spoken_anew_and_replaces_the_audio(world) -> None:  # type: ignore[no-untyped-def]
    for _ in range(2):
        world.renderer.render_preview(world.batch_id, world.rows[2])
    assert world.voice.texts == ["Asha Verma"] * 2
    assert len(kept(world)) == 1


def test_a_failed_preview_keeps_no_audio(world) -> None:  # type: ignore[no-untyped-def]
    """Audio that does not fit into the video must not make the row fail as well."""
    world.voice.seconds = 60.0
    world.renderer.render_preview(world.batch_id, world.rows[2])
    assert kept(world) == []


def test_the_queue_message_reaches_the_voice_job(world) -> None:  # type: ignore[no-untyped-def]
    broker = StubBroker()
    actors = register_actors(broker, world.renderer, WorkerConfig(), voices=world.renderer.speech)
    DramatiqJobQueue(broker).enqueue_voices(world.batch_id, [world.rows[3]])
    from dramatiq import Message

    message = Message.decode(next(iter(broker.queues[WorkerConfig().queue_name].queue)))
    assert actors.speak_rows is not None
    assert message.actor_name == actors.speak_rows.actor_name
    actors.speak_rows.fn(**message.kwargs)
    assert world.voice.texts == ["Ravi Kumar"]
