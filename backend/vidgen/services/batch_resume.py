"""Resume a paused batch (AC13).

A paused batch holds no queued jobs (the workers drop them), so resuming queues the waiting
rows again. A batch whose last row finished while it was paused is completed here, because no
job is left to do it.
"""

from __future__ import annotations

from dataclasses import replace
from uuid import UUID

from vidgen.domain.status import BatchAction, BatchState
from vidgen.ports.rows import ManifestInput
from vidgen.services.batch_support import (
    BatchContext,
    audit,
    describe,
    enqueue_rows,
    load_batch,
    transition,
)
from vidgen.services.batch_views import BatchView
from vidgen.services.render_support import write_manifest


def resume_batch(ctx: BatchContext, batch_id: UUID) -> BatchView:
    """Let a paused batch continue; anything that is not paused is refused."""
    manifest: ManifestInput | None = None
    with ctx.uow() as uow:
        batch = load_batch(uow, batch_id, lock=True)
        state = transition(batch, BatchAction.RESUME)
        batch = replace(batch, status=state.value, paused_at=None)
        row_ids = uow.batches.queued_row_ids(batch_id)
        if not row_ids and not uow.batches.counts([batch_id])[batch_id].get("PROCESSING", 0):
            batch = replace(batch, status=BatchState.COMPLETED.value, finished_at=ctx.clock.now())
            manifest = ManifestInput(batch.folder_name or "", list(uow.batches.iter_rows(batch_id)))
        uow.batches.save(batch)
        audit(ctx, uow, "BATCH_RESUMED", batch_id=str(batch_id))
        uow.commit()
        view = describe(ctx, uow, batch)
    if manifest is not None:
        write_manifest(ctx.storage, manifest)
    elif row_ids:
        # After the commit: a worker must see RUNNING. If the queue is down here, the
        # recovery pass queues the rows later.
        enqueue_rows(ctx, batch, row_ids)
    return view
