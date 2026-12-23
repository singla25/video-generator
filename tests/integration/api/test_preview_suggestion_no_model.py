"""A spelling already on the row is offered without loading a model in the web server."""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from typing import Any

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from tests.integration.api.batch_helpers import new_batch, post_action
from tests.integration.api.conftest import Env, EnvFactory
from tests.integration.api.test_batches_start import render_preview
from vidgen.api.container import build_cipher
from vidgen.infrastructure.db.row_store import SqlRowStore
from vidgen.infrastructure.local_ai import factory as ai_factory


class Forbidden:
    """The web server must not ask for this."""

    def transliterate(self, text: str, target_script: str) -> str:
        raise AssertionError("the web server loaded the spelling model")


@pytest.fixture
def local(make_env: EnvFactory, monkeypatch: pytest.MonkeyPatch) -> Env:
    real: Callable[..., Any] = ai_factory.build_ai_adapters

    def patched(settings: Any) -> Any:
        return dataclasses.replace(real(settings), transliterator=Forbidden())

    monkeypatch.setattr("vidgen.api.container.build_ai_adapters", patched)
    return make_env(ai_mode="local")


def test_the_stored_spelling_is_the_suggestion(local: Env) -> None:
    batch_id = new_batch(local)
    assert post_action(local, batch_id, "preview").status_code == 202
    fill_preview_row(local, batch_id, "आशा")
    render_preview(local, batch_id)
    preview = local.client.get(f"/batches/{batch_id}").json()["preview"]
    assert preview["suggested_spoken_name"] == "आशा"
    assert preview["spoken_name_confirmed"] is False


def fill_preview_row(env: Env, batch_id: str, spoken: str) -> None:
    """What the worker does before it renders the preview."""
    engine = create_engine(env.settings.database_url)
    store = SqlRowStore(sessionmaker(engine), build_cipher(env.settings))
    assert store.set_spoken_name(env.queue.previews[-1][1], spoken)
    engine.dispose()
