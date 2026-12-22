"""The 30-day auto-delete as a worker job: builds the real service and never raises (C-10)."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Protocol

from vidgen.api.container import build_cipher, default_queue
from vidgen.infrastructure.clock import SystemClock
from vidgen.infrastructure.db.uow import SqlUnitOfWork, uow_factory
from vidgen.infrastructure.sheets.reader import FileSheetReader
from vidgen.infrastructure.storage.local import LocalStorage
from vidgen.services.batch_retention import BatchRetention
from vidgen.services.batch_support import BatchContext
from vidgen.settings import Settings

logger = logging.getLogger(__name__)


class RetentionRunner(Protocol):
    """Anything that can purge expired batches."""

    def run_retention(self) -> int:
        """Delete everything past the retention period; returns how many batches went."""
        ...


def build_batch_retention(settings: Settings) -> BatchRetention:
    """The real retention service over the configured database and storage."""
    factory = uow_factory(settings.database_url)
    cipher = build_cipher(settings)
    return BatchRetention(
        BatchContext(
            uow=lambda: SqlUnitOfWork(factory, cipher),
            storage=LocalStorage(settings.storage_root),
            clock=SystemClock(),
            queue=default_queue(settings),  # never used by deletion; connects lazily
            reader=FileSheetReader(),
            max_sheet_rows=settings.max_sheet_rows,
            max_name_graphemes=settings.max_name_graphemes,
            retention_days=settings.retention_days,
        )
    )


def build_retention_job(
    settings: Settings, *, service: RetentionRunner | None = None
) -> Callable[[], int]:
    """A pass that deletes expired batches; failures are logged (type only) and return 0."""
    runner: RetentionRunner | None = service

    def job() -> int:
        nonlocal runner
        try:
            if runner is None:
                runner = build_batch_retention(settings)
            count = runner.run_retention()
        except Exception as error:
            # Only the type: messages and paths can carry personal data (names, folders).
            logger.error("retention failed: %s", type(error).__name__)
            return 0
        if count > 0:
            logger.info("expired batches deleted", extra={"count": count})
        return count

    return job
