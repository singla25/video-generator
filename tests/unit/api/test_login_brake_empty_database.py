"""Round 4 finding 4: on an empty database (no tables) failed logins are still counted, in memory.

Before this, ``tolerant()`` skipped the whole login bookkeeping when the schema is empty, so the
password could be guessed without limit until the first migration. The counter is per process and
lost on restart; it only covers that one state. When the tables exist the Postgres guard is used.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from tests.fixtures.doubles import (
    FakeClock,
    FakeJobQueue,
    FakeSpeechToText,
    FakeVideoProbe,
    InMemoryStorage,
)
from tests.fixtures.redis_double import DSN
from tests.fixtures.schema_doubles import FakeSchemaReader
from tests.integration.api.conftest import make_settings
from vidgen.api.app import create_app
from vidgen.api.deps import AppDeps

URL = "sqlite://"
MAX_FAILURES = 5  # settings.login_max_failures default
LOCKOUT_MINUTES = 15  # settings.login_lockout_minutes default
WRONG = {"password": "definitely not the password"}


class Beat:
    """Heartbeat double: the worker is alive."""

    def beat(self) -> None:
        """Nothing to do."""

    def is_alive(self) -> bool:
        """Always alive."""
        return True


def build(tmp_path: Path, reader: FakeSchemaReader, clock: FakeClock) -> TestClient:
    """An API on a database without tables (sqlite in memory), as in the schema-gate tests."""
    assert "schema_reader" in {f.name for f in dataclasses.fields(AppDeps)}
    deps = AppDeps(
        clock=clock,
        speech_to_text=FakeSpeechToText(),
        video_probe=FakeVideoProbe(),
        storage=InMemoryStorage(),
        job_queue=FakeJobQueue(),
        worker_heartbeat=Beat(),
        schema_reader=reader,
    )
    settings = make_settings(URL, tmp_path, redis_url=DSN)
    return TestClient(create_app(settings, deps=deps), raise_server_exceptions=False)


@pytest.fixture
def clock() -> FakeClock:
    """The injected clock the app reads."""
    return FakeClock()


def test_empty_database_locks_the_client_after_the_failure_limit(
    tmp_path: Path, clock: FakeClock
) -> None:
    """The fifth wrong password is still a 401; the next attempt is a 429 with Retry-After."""
    api = build(tmp_path, FakeSchemaReader(None), clock)
    statuses = [api.post("/auth/login", json=WRONG).status_code for _ in range(MAX_FAILURES)]
    assert statuses == [401] * MAX_FAILURES
    locked = api.post("/auth/login", json=WRONG)
    assert locked.status_code == 429
    assert int(locked.headers["Retry-After"]) > 0


def test_the_lockout_ends_after_its_time(tmp_path: Path, clock: FakeClock) -> None:
    """After the lockout the client may try again (and gets 401 for a wrong password)."""
    api = build(tmp_path, FakeSchemaReader(None), clock)
    for _ in range(MAX_FAILURES):
        api.post("/auth/login", json=WRONG)
    assert api.post("/auth/login", json=WRONG).status_code == 429
    clock.advance(minutes=LOCKOUT_MINUTES + 1)
    assert api.post("/auth/login", json=WRONG).status_code == 401


def test_fewer_failures_than_the_limit_never_lock(tmp_path: Path, clock: FakeClock) -> None:
    """Four wrong passwords do not lock; every one is a plain 401."""
    api = build(tmp_path, FakeSchemaReader(None), clock)
    statuses = [api.post("/auth/login", json=WRONG).status_code for _ in range(MAX_FAILURES - 1)]
    assert statuses == [401] * (MAX_FAILURES - 1)


def test_failures_outside_the_window_do_not_add_up(tmp_path: Path, clock: FakeClock) -> None:
    """Failures spread over more than the window (15 minutes) start a new count."""
    api = build(tmp_path, FakeSchemaReader(None), clock)
    for _ in range(MAX_FAILURES - 1):
        api.post("/auth/login", json=WRONG)
    clock.advance(minutes=LOCKOUT_MINUTES + 1)
    assert api.post("/auth/login", json=WRONG).status_code == 401
    assert api.post("/auth/login", json=WRONG).status_code == 401


def test_the_response_never_says_the_database_is_empty(tmp_path: Path, clock: FakeClock) -> None:
    """The throttled answer is the same fixed text as with a normal database."""
    api = build(tmp_path, FakeSchemaReader(None), clock)
    for _ in range(MAX_FAILURES):
        api.post("/auth/login", json=WRONG)
    text = api.post("/auth/login", json=WRONG).text.lower()
    for marker in ("empty", "migration", "sqlite", "traceback"):
        assert marker not in text
