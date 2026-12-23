"""Batch deletion and the retention job (AC17, A8, B12, C5)."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from datetime import datetime, timedelta
from uuid import UUID

from vidgen.domain.status import BatchState
from vidgen.ports.batches import BatchRecord
from vidgen.services.audit import ACTOR_ADMIN, ACTOR_SYSTEM
from vidgen.services.batch_support import BatchContext, audit
from vidgen.services.errors import BatchNotFoundError
from vidgen.services.speech_cache import drop_speech
from vidgen.services.storage_cleanup import delete_stored

REASON_RETENTION = "retention"
PAUSED = BatchState.PAUSED.value
MANIFEST_NAME = "manifest.csv"  # written by the worker; it holds personal data (A7)


class BatchRetention:
    """Removes batches with their rows, files and personal data."""

    def __init__(self, ctx: BatchContext) -> None:
        self._ctx = ctx

    def delete(
        self,
        batch_id: UUID,
        *,
        actor: str = ACTOR_ADMIN,
        reason: str | None = None,
        only_if: Callable[[BatchRecord], bool] | None = None,
    ) -> bool:
        """Delete a batch: database rows first, then every stored file (sheet, preview, outputs).

        ``only_if`` is asked under the row lock; when it says no, nothing happens (False).
        """
        ctx = self._ctx
        with ctx.uow() as uow:
            batch = uow.batches.get(batch_id, lock=True)
            if batch is None:
                raise BatchNotFoundError
            if only_if is not None and not only_if(batch):
                return False
            manifest = f"{batch.folder_name}/{MANIFEST_NAME}" if batch.folder_name else None
            keys = [
                batch.sheet_key,
                batch.preview.key,
                manifest,
                *uow.batches.output_keys(batch_id),
            ]
            uow.batches.delete(batch_id)
            details = {"batch_id": str(batch_id)} | ({"reason": reason} if reason else {})
            audit(ctx, uow, "BATCH_DELETED", actor=actor, **details)
            uow.commit()
        delete_stored(self._ctx.storage, [key for key in keys if key])
        drop_speech(self._ctx.storage, batch_id)
        return True

    def run_retention(self) -> int:
        """Delete everything past the retention period; returns how many batches went."""
        ctx = self._ctx
        cutoff = ctx.clock.now() - timedelta(days=ctx.retention_days)
        with ctx.uow() as uow:
            expired = uow.batches.expired(cutoff)
        deleted = 0
        for batch_id in expired:
            try:
                self.delete(batch_id, actor=ACTOR_SYSTEM, reason=REASON_RETENTION)
            except BatchNotFoundError:
                continue  # removed by someone else in the meantime
            deleted += 1
        return deleted + self._expire_paused(cutoff)

    def _expire_paused(self, cutoff: datetime) -> int:
        """Delete batches left paused since before ``cutoff``; start the clock where unknown."""
        ctx = self._ctx
        with ctx.uow() as uow:
            paused = uow.batches.paused_ids()
        deleted = 0
        for batch_id in paused:
            with ctx.uow() as uow:
                batch = uow.batches.get(batch_id, lock=True)
                if batch is not None and batch.status == PAUSED and batch.paused_at is None:
                    uow.batches.save(replace(batch, paused_at=ctx.clock.now()))
                    uow.commit()
                    continue

            def overdue(current: BatchRecord) -> bool:
                since = current.paused_at  # checked again: it may have been resumed just now
                return current.status == PAUSED and since is not None and since < cutoff

            try:
                deleted += self.delete(
                    batch_id, actor=ACTOR_SYSTEM, reason=REASON_RETENTION, only_if=overdue
                )
            except BatchNotFoundError:
                continue
        return deleted
