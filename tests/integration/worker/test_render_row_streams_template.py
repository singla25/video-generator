"""The worker copies the template to disk in chunks; it never loads the whole video (CLAUDE.md s4).

Before this change ``template.write_bytes(source.read())`` held the full template (up to 500 MB,
``max_video_bytes``) in memory once per row and per worker thread.
"""

from __future__ import annotations

import io
from typing import Any

from tests.integration.worker.world import TEMPLATE_KEY, World

# A read this large is "the whole file" for any template we test with; the real limit is 500 MB.
WHOLE_FILE_BYTES = 1024 * 1024


class RecordingHandle(io.BytesIO):
    """A stored file that records how it is read."""

    def __init__(self, data: bytes, reads: list[int | None]) -> None:
        super().__init__(data)
        self._reads = reads

    def read(self, size: int | None = -1) -> bytes:
        """Record the requested size, then read."""
        self._reads.append(size)
        return super().read(size)


def _record_template_reads(world: World) -> list[int | None]:
    """Make the world's storage hand out a recording handle for the template video."""
    reads: list[int | None] = []
    original_open: Any = world.storage.open

    def open_recording(key: str) -> Any:
        handle = original_open(key)
        if key != TEMPLATE_KEY:
            return handle
        return RecordingHandle(handle.read(), reads)

    world.storage.open = open_recording  # type: ignore[method-assign]
    return reads


def test_template_is_copied_in_bounded_chunks(world: World) -> None:
    """Every read of the template names a size, and none asks for the whole file."""
    reads = _record_template_reads(world)
    world.renderer.render(world.batch_id, world.rows[2])
    assert reads, "the template was not read through the storage handle"
    assert all(size is not None and 0 < size < WHOLE_FILE_BYTES for size in reads), reads
