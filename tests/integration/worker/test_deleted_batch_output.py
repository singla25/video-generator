"""A batch deleted while a row or preview renders must leave no file behind (AC17, C5)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import delete
from sqlalchemy.orm import Session

from tests.integration.worker.world import World
from vidgen.infrastructure.db.models import Batch, BatchRow


def delete_batch(world: World) -> None:
    """Remove the batch and its rows, as the API's delete does."""
    with Session(world.engine) as session:
        session.execute(delete(BatchRow).where(BatchRow.batch_id == world.batch_id))
        session.execute(delete(Batch).where(Batch.id == world.batch_id))
        session.commit()


def delete_during_encode(world: World) -> None:
    """Delete the batch while the video is being made."""
    original = world.encoder.render

    def render(*args: Any, **kwargs: Any) -> None:
        original(*args, **kwargs)
        delete_batch(world)

    world.encoder.render = render  # type: ignore[method-assign]


def test_a_row_of_a_deleted_batch_leaves_no_video(world: World) -> None:
    """The finished video holds a person's name and nothing would ever remove it."""
    delete_during_encode(world)
    world.renderer.render(world.batch_id, world.rows[2])
    assert world.expected_key("A1") not in world.storage.files
