"""Retention schedule, unit level: setting, build_retention_job, build_periodic_tasks.

EXPECTED API
  Settings.retention_interval_seconds: float = 3600 (gt 0), env VIDGEN_RETENTION_INTERVAL_SECONDS
  vidgen.worker.retention_wiring.build_retention_job(settings, *, service=None) -> Callable[[], int]
      calls service.run_retention(); INFO log only when the count is above zero; never raises:
      an Exception is logged at ERROR (type only, no message, no traceback) and 0 is returned.
  vidgen.worker.runner.build_periodic_tasks(settings, broker, *, requeue_job=None,
      cleanup_job=None, retention_job=None) -> [requeue, cleanup, retention] PeriodicTasks.
  PeriodicTask exposes read-only ``interval_seconds`` and ``job`` (assumed by these tests).
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from pathlib import Path

import pytest
from pydantic import ValidationError

from tests.integration.api.conftest import make_settings
from vidgen.settings import Settings
from vidgen.worker import runner
from vidgen.worker.retention_wiring import build_retention_job
from vidgen.worker.runner import build_periodic_tasks

URL = "postgresql+psycopg://vidgen:devpassword@127.0.0.1:5432/vidgen_unit_nodb_test"
CANARY = "Canary Person batch-folder/CANARY1.mp4"
WAIT = 5.0


class FakeRetention:
    """A RetentionRunner double: returns scripted counts or raises, and counts the calls."""

    def __init__(self, *results: int | BaseException) -> None:
        self._results = list(results)
        self.calls = 0
        self.called = threading.Semaphore(0)

    def run_retention(self) -> int:
        """Return the next scripted result (the last one repeats) or raise it."""
        self.calls += 1
        self.called.release()
        result = self._results[min(self.calls, len(self._results)) - 1]
        if isinstance(result, BaseException):
            raise result
        return result


def settings_for(tmp_path: Path, **overrides: object) -> Settings:
    """Throwaway settings; no database is touched by these tests."""
    return make_settings(URL, tmp_path, **overrides)


def noop() -> int:
    """A job that does nothing."""
    return 0


def log_text(caplog: pytest.LogCaptureFixture) -> str:
    """Every captured record fully formatted (message, extras are not included, traceback is)."""
    return "\n".join(caplog.handler.format(record) for record in caplog.records)


# ---- setting ---------------------------------------------------------------------------


def test_retention_interval_defaults_to_one_hour_and_days_to_thirty(tmp_path: Path) -> None:
    settings = settings_for(tmp_path)
    assert settings.retention_interval_seconds == 3600.0
    assert settings.retention_days == 30


def test_retention_interval_is_read_from_the_environment(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("VIDGEN_RETENTION_INTERVAL_SECONDS", "42.5")
    assert settings_for(tmp_path).retention_interval_seconds == 42.5


@pytest.mark.parametrize("value", [0, -1, -0.5])
def test_non_positive_retention_interval_is_rejected(tmp_path: Path, value: float) -> None:
    with pytest.raises(ValidationError):
        settings_for(tmp_path, retention_interval_seconds=value)


# ---- build_retention_job ---------------------------------------------------------------


def test_job_calls_run_retention_and_returns_the_count(tmp_path: Path) -> None:
    service = FakeRetention(3)
    assert build_retention_job(settings_for(tmp_path), service=service)() == 3
    assert service.calls == 1


def test_job_logs_the_count_at_info_when_batches_were_deleted(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    job = build_retention_job(settings_for(tmp_path), service=FakeRetention(2))
    with caplog.at_level(logging.INFO):
        job()
    infos = [r for r in caplog.records if r.levelno == logging.INFO]
    assert any(getattr(r, "count", None) == 2 for r in infos)


def test_job_is_silent_when_nothing_was_deleted(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    job = build_retention_job(settings_for(tmp_path), service=FakeRetention(0))
    with caplog.at_level(logging.DEBUG):
        assert job() == 0
    assert [r for r in caplog.records if r.levelno >= logging.INFO] == []


@pytest.mark.parametrize("error", [RuntimeError(CANARY), OSError(CANARY), ValueError(CANARY)])
def test_job_never_raises_logs_the_error_type_and_returns_zero(
    tmp_path: Path, caplog: pytest.LogCaptureFixture, error: Exception
) -> None:
    job = build_retention_job(settings_for(tmp_path), service=FakeRetention(error))
    with caplog.at_level(logging.DEBUG):
        assert job() == 0
    assert [r for r in caplog.records if r.levelno == logging.ERROR]
    text = log_text(caplog)
    assert type(error).__name__ in text
    for forbidden in ("Canary", "CANARY1", "batch-folder"):
        assert forbidden not in text


def test_job_does_not_swallow_a_keyboard_interrupt(tmp_path: Path) -> None:
    """Only Exception is caught; shutdown signals still get through."""
    job = build_retention_job(settings_for(tmp_path), service=FakeRetention(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt):
        job()


# ---- build_periodic_tasks --------------------------------------------------------------


def test_three_tasks_in_order_with_their_intervals(tmp_path: Path) -> None:
    settings = settings_for(
        tmp_path,
        requeue_interval_seconds=11.0,
        temp_cleanup_interval_seconds=22.0,
        retention_interval_seconds=33.0,
    )
    jobs = (lambda: 1, lambda: 2, lambda: 3)
    tasks = build_periodic_tasks(
        settings, object(), requeue_job=jobs[0], cleanup_job=jobs[1], retention_job=jobs[2]
    )
    assert [t.interval_seconds for t in tasks] == [11.0, 22.0, 33.0]
    assert [t.job for t in tasks] == list(jobs)


def test_default_intervals_are_five_minutes_then_two_hours(tmp_path: Path) -> None:
    tasks = build_periodic_tasks(
        settings_for(tmp_path), object(), requeue_job=noop, cleanup_job=noop, retention_job=noop
    )
    assert [t.interval_seconds for t in tasks] == [300.0, 3600.0, 3600.0]


def test_missing_jobs_default_to_the_real_builders(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    settings, broker = settings_for(tmp_path), object()
    seen: list[tuple[str, tuple[object, ...]]] = []

    def fake(name: str) -> Callable[..., Callable[[], object]]:
        def build(*args: object) -> Callable[[], object]:
            seen.append((name, args))
            return lambda: name

        return build

    monkeypatch.setattr(runner, "build_requeue_job", fake("requeue"))
    monkeypatch.setattr(runner, "build_temp_cleanup_job", fake("cleanup"))
    monkeypatch.setattr(runner, "build_retention_job", fake("retention"))
    tasks = build_periodic_tasks(settings, broker)
    assert seen == [
        ("requeue", (settings, broker)),
        ("cleanup", (settings,)),
        ("retention", (settings,)),
    ]
    assert [t.job() for t in tasks] == ["requeue", "cleanup", "retention"]


def test_the_schedule_runs_run_retention_when_the_retention_task_starts(tmp_path: Path) -> None:
    """The point of C-10: the worker's schedule really reaches run_retention."""
    service = FakeRetention(0)
    settings = settings_for(tmp_path, retention_interval_seconds=3600)
    job = build_retention_job(settings, service=service)
    tasks = build_periodic_tasks(
        settings, object(), requeue_job=noop, cleanup_job=noop, retention_job=job
    )
    retention = tasks[2]
    try:
        retention.start()
        assert service.calls == 1  # PeriodicTask runs once before start() returns
    finally:
        retention.stop()


def test_the_task_keeps_ticking_after_a_failing_run(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    service = FakeRetention(RuntimeError(CANARY), RuntimeError(CANARY), 4)
    settings = settings_for(tmp_path, retention_interval_seconds=0.01)
    job = build_retention_job(settings, service=service)
    task = build_periodic_tasks(
        settings, object(), requeue_job=noop, cleanup_job=noop, retention_job=job
    )[2]
    with caplog.at_level(logging.INFO):
        task.start()
        try:
            for _ in range(3):
                assert service.called.acquire(timeout=WAIT)
        finally:
            task.stop()
    assert service.calls >= 3
    assert "CANARY1" not in log_text(caplog)


def test_stopping_the_tasks_leaves_no_thread_running(tmp_path: Path) -> None:
    settings = settings_for(tmp_path, retention_interval_seconds=0.01)
    service = FakeRetention(0)
    tasks = build_periodic_tasks(
        settings,
        object(),
        requeue_job=noop,
        cleanup_job=noop,
        retention_job=build_retention_job(settings, service=service),
    )
    before = threading.active_count()
    for task in tasks:
        task.start()
    for task in reversed(tasks):
        task.stop()
    assert threading.active_count() == before
    seen = service.calls
    threading.Event().wait(0.05)
    assert service.calls == seen
