"""A template has its own unique dropdown name, apart from the word to replace."""

from __future__ import annotations

from typing import Any

import pytest

from tests.fixtures.doubles import VALID_VIDEO
from tests.integration.api.conftest import Env


def upload(env: Env, display_name: str | None, word: str = "Rahul") -> Any:
    data = {"original_name": word}
    if display_name is not None:
        data["display_name"] = display_name
    files = {"video": ("t.mp4", VALID_VIDEO, "video/mp4")}
    return env.client.post("/templates", files=files, data=data, headers=env.csrf)


def rename(env: Env, template_id: str, name: str) -> Any:
    url = f"/templates/{template_id}/display-name"
    return env.client.put(url, json={"display_name": name}, headers=env.csrf)


def check(env: Env, name: str, template_id: str | None = None) -> Any:
    params = {"name": name} | ({"template_id": template_id} if template_id else {})
    response = env.client.get("/templates/display-name", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def test_the_name_is_stored_trimmed_apart_from_the_word(env: Env) -> None:
    body = upload(env, "  Diwali   offer ").json()
    assert (body["display_name"], body["original_name"]) == ("Diwali offer", "Rahul")
    listed = env.client.get("/templates").json()["templates"]
    assert listed[0]["display_name"] == "Diwali offer"


def test_without_a_name_it_stays_empty(env: Env) -> None:
    assert upload(env, None).json()["display_name"] is None


@pytest.mark.parametrize("taken", ["Diwali", " diwali ", "DIWALI"])
def test_a_taken_name_is_refused_and_nothing_is_stored(env: Env, taken: str) -> None:
    upload(env, "Diwali")
    stored = len(env.storage.files)
    response = upload(env, taken)
    assert response.status_code == 409
    assert response.json()["code"] == "TEMPLATE_NAME_TAKEN"
    assert len(env.storage.files) == stored


def test_the_word_of_an_unnamed_template_counts_as_taken(env: Env) -> None:
    upload(env, None, word="Rahul")
    assert upload(env, "rahul").status_code == 409


def test_free_names_are_suggested(env: Env) -> None:
    upload(env, "Diwali")
    upload(env, "Diwali 2")
    assert check(env, "diwali") == {
        "available": False,
        "suggestions": ["diwali 3", "diwali 4", "diwali 5"],
    }
    assert check(env, "Holi") == {"available": True, "suggestions": []}


def test_a_long_name_still_gets_suggestions_that_fit(env: Env) -> None:
    long = "x" * 60
    upload(env, long)
    suggestions = check(env, long)["suggestions"]
    assert suggestions and all(len(s) <= 60 for s in suggestions)


def test_an_existing_template_can_be_renamed(env: Env) -> None:
    template_id = upload(env, None).json()["id"]
    assert rename(env, template_id, "Diwali").json()["display_name"] == "Diwali"
    assert rename(env, template_id, "diwali").status_code == 200  # its own name
    assert check(env, "Diwali", template_id)["available"] is True


def test_renaming_to_anothers_name_is_refused(env: Env) -> None:
    upload(env, "Diwali")
    second = upload(env, "Holi").json()["id"]
    assert rename(env, second, "DIWALI").status_code == 409


@pytest.mark.parametrize("bad", ["", "   ", "x" * 61, "a\nb\x00"])
def test_an_unusable_name_is_refused(env: Env, bad: str) -> None:
    template_id = upload(env, "Diwali").json()["id"]
    assert rename(env, template_id, bad).status_code == 422


def test_an_unknown_template_is_404(env: Env) -> None:
    missing = "00000000-0000-0000-0000-000000000000"
    assert rename(env, missing, "Diwali").status_code == 404
