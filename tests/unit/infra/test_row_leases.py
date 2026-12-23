"""Row leases on Redis, and the queue settings that hand a dead worker's jobs back quickly."""

from __future__ import annotations

import time
from typing import Any
from uuid import uuid4

from redis.exceptions import RedisError

from vidgen.infrastructure.queue.redis_leases import RedisRowLeases


class FakeRedis:
    def __init__(self, *, broken: bool = False) -> None:
        self.keys: dict[str, int] = {}
        self.writes = 0
        self.broken = broken

    def set(self, key: str, value: str, ex: int) -> None:
        self._fail()
        self.writes += 1
        self.keys[key] = ex

    def delete(self, key: str) -> None:
        self._fail()
        self.keys.pop(key, None)

    def exists(self, key: str) -> int:
        self._fail()
        return int(key in self.keys)

    def _fail(self) -> None:
        if self.broken:
            raise RedisError("down")


def test_a_held_row_is_reported_and_forgotten_on_release() -> None:
    client: Any = FakeRedis()
    leases, row_id = RedisRowLeases(client, ttl_seconds=30), uuid4()

    with leases.hold(row_id):
        assert leases.held(row_id)
        assert list(client.keys.values()) == [30]

    assert not leases.held(row_id)


def test_the_lease_is_renewed_while_the_row_is_held() -> None:
    client: Any = FakeRedis()
    leases = RedisRowLeases(client, ttl_seconds=30, renew_seconds=0.01)

    with leases.hold(uuid4()):
        time.sleep(0.1)

    assert client.writes >= 3


def test_redis_being_down_neither_fails_the_render_nor_frees_a_row() -> None:
    """Edge: unknown means "still held", so a row is never rendered twice by mistake."""
    leases, row_id = RedisRowLeases(FakeRedis(broken=True)), uuid4()

    with leases.hold(row_id):
        assert leases.held(row_id)
