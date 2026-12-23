"""Listen to names before the render: POST and GET /batches/{id}/voices, GET .../rows/{n}/voice."""

from __future__ import annotations

import io
from typing import Any
from uuid import UUID

import pytest
from sqlalchemy import Engine

from tests.integration.api.batch_helpers import (
    approve_preview,
    new_batch,
    people,
    post_action,
    row_ids,
    running_batch,
    set_rows,
)
from tests.integration.api.conftest import Env, EnvFactory
from vidgen.services.speech_cache import speech_folder, speech_key


def ask(env: Env, batch_id: str, rows: list[int], **body: Any) -> Any:
    payload = {"row_numbers": rows, **body}
    return env.client.post(f"/batches/{batch_id}/voices", json=payload, headers=env.csrf)


def states(env: Env, batch_id: str, rows: list[int]) -> dict[int, bool]:
    response = env.client.get(f"/batches/{batch_id}/voices", params={"row": rows})
    assert response.status_code == 200, response.text
    return {v["row_number"]: v["ready"] for v in response.json()["voices"]}


def speak(env: Env, db: Engine, batch_id: str, number: int, words: str, audio: bytes) -> None:
    """Stand in for the worker."""
    template = env.client.get(f"/batches/{batch_id}").json()["template_id"]
    with env.app.state.container.batches._ctx.uow() as uow:
        template_key = uow.templates.get(UUID(template)).video_key
    key = speech_key(UUID(batch_id), row_ids(db, batch_id)[number], template_key, words)
    env.storage.write(key, io.BytesIO(audio))


@pytest.fixture
def draft(env: Env) -> str:
    batch_id = new_batch(env, people(4))
    approve_preview(env, batch_id)
    return batch_id


def test_names_are_queued_then_can_be_heard(env: Env, db: Engine, draft: str) -> None:
    response = ask(env, draft, [3, 4])
    assert response.status_code == 202, response.text
    assert response.json() == {
        "voices": [{"row_number": 3, "ready": False}, {"row_number": 4, "ready": False}]
    }
    ids = row_ids(db, draft)
    assert env.queue.voices == [(UUID(draft), [ids[3], ids[4]])]
    speak(env, db, draft, 3, "Person B जी", b"RIFF-three")
    assert states(env, draft, [3, 4]) == {3: True, 4: False}
    heard = env.client.get(f"/batches/{draft}/rows/3/voice")
    assert (heard.status_code, heard.content) == (200, b"RIFF-three")
    assert heard.headers["content-type"] == "audio/wav"
    assert heard.headers["cache-control"] == "no-store"


def test_a_name_that_can_be_heard_is_not_spoken_again(env: Env, db: Engine, draft: str) -> None:
    speak(env, db, draft, 3, "Person B जी", b"x")
    assert ask(env, draft, [3]).json()["voices"] == [{"row_number": 3, "ready": True}]
    assert env.queue.voices == []


def test_say_it_again_replaces_the_audio(env: Env, db: Engine, draft: str) -> None:
    speak(env, db, draft, 3, "Person B जी", b"x")
    assert ask(env, draft, [3], again=True).json()["voices"] == [{"row_number": 3, "ready": False}]
    assert len(env.queue.voices) == 1
    assert env.client.get(f"/batches/{draft}/rows/3/voice").status_code == 404


def test_a_corrected_spelling_needs_new_audio(env: Env, db: Engine, draft: str) -> None:
    speak(env, db, draft, 3, "Person B जी", b"x")
    url = f"/batches/{draft}/rows/3/spoken-name"
    assert env.client.put(url, json={"spoken_name": "कबीर"}, headers=env.csrf).status_code == 200
    assert states(env, draft, [3]) == {3: False}
    speak(env, db, draft, 3, "कबीर जी", b"new")
    assert env.client.get(f"/batches/{draft}/rows/3/voice").content == b"new"


def test_the_preview_row_is_left_out(env: Env, draft: str) -> None:
    assert states(env, draft, [2, 3]) == {3: False}


def test_a_row_with_a_video_and_an_unknown_row_are_left_out(
    env: Env, db: Engine, draft: str
) -> None:
    set_rows(db, draft, [3], status="COMPLETED")
    assert ask(env, draft, [3, 99]).json() == {"voices": []}
    assert env.queue.voices == []
    assert env.client.get(f"/batches/{draft}/rows/3/voice").status_code == 404


def test_a_running_batch_is_refused(env: Env) -> None:
    batch_id = running_batch(env, people(3))
    response = ask(env, batch_id, [3])
    assert (response.status_code, response.json()["code"]) == (409, "INVALID_STATE")
    post_action(env, batch_id, "pause")
    assert ask(env, batch_id, [3]).status_code == 202


def test_cloud_mode_says_it_is_not_available(make_env: EnvFactory) -> None:
    env = make_env()
    batch_id = new_batch(env, people(3))
    service = env.app.state.container.batches._voices
    service._ctx = type("Ctx", (), {"voice_preview": False})()
    response = ask(env, batch_id, [3])
    assert (response.status_code, response.json()["code"]) == (409, "VOICES_UNAVAILABLE")
    assert "this computer" in response.json()["message"]


@pytest.mark.parametrize("rows", [[], list(range(51))])
def test_no_rows_or_too_many_are_refused(env: Env, draft: str, rows: list[int]) -> None:
    assert ask(env, draft, rows).status_code == 422


def test_csrf_and_a_known_batch_are_needed(env: Env, draft: str) -> None:
    url = f"/batches/{draft}/voices"
    assert env.client.post(url, json={"row_numbers": [3]}).status_code == 403
    assert ask(env, "00000000-0000-0000-0000-000000000000", [3]).status_code == 404


def test_deleting_the_batch_deletes_the_audio(env: Env, db: Engine, draft: str) -> None:
    speak(env, db, draft, 3, "Person B जी", b"x")
    assert env.client.delete(f"/batches/{draft}", headers=env.csrf).status_code == 204
    assert not env.storage.folder_exists(speech_folder(UUID(draft)))
