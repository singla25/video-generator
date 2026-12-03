"""In-memory login state, used only while the database has no tables (round 4 finding 4).

On an empty database the Postgres store cannot exist, so without this the Admin could guess the
password without limit until the first migration. The state lives in this process only and is
lost on restart: it is a stop-gap for that one state, never a replacement for the shared store.
"""

from __future__ import annotations

import threading
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime

from vidgen.services.login_guard import GLOBAL_KEY, AttemptState, LoginTransaction


class _MemoryTransaction:
    """Both states for one attempt; ``save`` writes them back to the shared dictionary."""

    def __init__(self, store: InMemoryLoginStateStore, key: str) -> None:
        self._store = store
        self._key = key
        self.client = store.states.get(key, AttemptState())
        self.total = store.states.get(GLOBAL_KEY, AttemptState())

    def save(self, client: AttemptState, total: AttemptState, *, prune_before: datetime) -> None:
        """Store both states and forget clients whose window and lock are over."""
        self._store.states[self._key] = client
        self._store.states[GLOBAL_KEY] = total
        stale = [
            key
            for key, state in self._store.states.items()
            if key != GLOBAL_KEY and _is_over(state, prune_before)
        ]
        for key in stale:
            del self._store.states[key]


def _is_over(state: AttemptState, prune_before: datetime) -> bool:
    """True when nothing about this client needs to be remembered any more."""
    if state.is_empty:
        return True
    started = state.window_started_at
    locked = state.locked_until
    return (started is None or started < prune_before) and (locked is None or locked < prune_before)


class InMemoryLoginStateStore:
    """``LoginStateStore`` that keeps the counters in a dictionary behind one lock."""

    def __init__(self) -> None:
        self.states: dict[str, AttemptState] = {}
        self._lock = threading.Lock()

    @contextmanager
    def transaction(self, client_key: str) -> Iterator[LoginTransaction]:
        """Hold the lock for the whole check-and-save, like a row lock in Postgres."""
        with self._lock:
            yield _MemoryTransaction(self, client_key)
