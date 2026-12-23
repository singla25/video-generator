"""Row leases on Redis: a short-lived key that a worker renews while it renders a row.

A killed worker stops renewing, so its rows can be taken over within seconds instead of after
the whole row timeout. Errors never fail a render; an unknown lease counts as held.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from uuid import UUID

from redis.exceptions import RedisError

from vidgen.infrastructure.queue.redis_heartbeat import HeartbeatLoop

logger = logging.getLogger(__name__)

KEY_PREFIX = "vidgen:row-lease:"
LEASE_TTL_SECONDS = 30
LEASE_RENEW_SECONDS = 5.0


class _Renewal:
    """One row's lease, in the shape ``HeartbeatLoop`` calls."""

    def __init__(self, client: Any, key: str, ttl_seconds: int) -> None:
        self._client, self._key, self._ttl = client, key, ttl_seconds

    def beat(self) -> None:
        """Renew the key; a Redis error is logged (type only) and not raised."""
        try:
            self._client.set(self._key, "1", ex=self._ttl)
        except RedisError as exc:
            logger.error("row lease failed", extra={"error_type": type(exc).__name__})


class RedisRowLeases:
    """``RowLeases`` backed by one expiring Redis key per row (ids only, never names)."""

    def __init__(
        self,
        client: Any,
        *,
        ttl_seconds: int = LEASE_TTL_SECONDS,
        renew_seconds: float = LEASE_RENEW_SECONDS,
    ) -> None:
        self._client = client
        self._ttl = ttl_seconds
        self._renew = renew_seconds

    @contextmanager
    def hold(self, row_id: UUID) -> Iterator[None]:
        """Write the lease, keep renewing it, and remove it when the block ends."""
        key = f"{KEY_PREFIX}{row_id}"
        loop = HeartbeatLoop(_Renewal(self._client, key, self._ttl), self._renew)
        loop.start()
        try:
            yield
        finally:
            loop.stop()
            try:
                self._client.delete(key)
            except RedisError as exc:  # it expires by itself
                logger.error("row lease release failed", extra={"error_type": type(exc).__name__})

    def held(self, row_id: UUID) -> bool:
        """True while the key exists; also True when Redis cannot be asked."""
        try:
            return bool(self._client.exists(f"{KEY_PREFIX}{row_id}"))
        except RedisError as exc:
            logger.error("row lease check failed", extra={"error_type": type(exc).__name__})
            return True
