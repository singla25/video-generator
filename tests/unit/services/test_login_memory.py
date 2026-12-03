"""The in-memory login state store (round 4 finding 4): same rules as the shared store."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from vidgen.services.login_guard import LoginGuard, LoginRules
from vidgen.services.login_memory import InMemoryLoginStateStore

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=UTC)
RULES = LoginRules(
    max_failures=3,
    max_failures_global=50,
    window=timedelta(minutes=15),
    lockout=timedelta(minutes=15),
    throttle_gap=timedelta(seconds=5),
)


def _guard() -> tuple[LoginGuard, InMemoryLoginStateStore]:
    store = InMemoryLoginStateStore()
    return LoginGuard(RULES, store), store


def test_a_client_is_locked_after_the_failure_limit() -> None:
    """Three failures lock the client; the wait is reported in whole seconds."""
    guard, _ = _guard()
    for _ in range(RULES.max_failures):
        assert guard.begin_attempt("10.0.0.1", NOW) is None
        guard.record_failure("10.0.0.1", NOW)
    wait = guard.begin_attempt("10.0.0.1", NOW)
    assert wait == int(RULES.lockout.total_seconds())


def test_other_clients_are_not_locked() -> None:
    """The count is per client key."""
    guard, _ = _guard()
    for _ in range(RULES.max_failures):
        guard.record_failure("10.0.0.1", NOW)
    assert guard.begin_attempt("10.0.0.2", NOW) is None


def test_a_success_forgets_the_clients_failures() -> None:
    """After a correct password the failure count starts again."""
    guard, _ = _guard()
    guard.record_failure("10.0.0.1", NOW)
    guard.record_failure("10.0.0.1", NOW)
    guard.record_success("10.0.0.1", NOW)
    guard.record_failure("10.0.0.1", NOW)
    assert guard.begin_attempt("10.0.0.1", NOW) is None


def test_old_clients_are_forgotten_so_memory_stays_small() -> None:
    """Entries whose window and lock are over are pruned on the next save."""
    guard, store = _guard()
    guard.record_failure("10.0.0.1", NOW)
    later = NOW + RULES.window + timedelta(minutes=1)
    guard.record_failure("10.0.0.2", later)
    assert "10.0.0.1" not in store.states
    assert "10.0.0.2" in store.states
