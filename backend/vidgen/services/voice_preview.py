"""Listen to the names of a batch before any video is made.

The worker speaks the rows a person asks for and keeps the audio; the render then uses that same
audio, so what was heard is what the video says. Whether a row can be heard is read from storage:
there is no extra state to keep. The audio and names are personal data and are never logged.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import BinaryIO
from uuid import UUID

from vidgen.domain.validation import effective_spoken_name
from vidgen.ports import UnitOfWork
from vidgen.ports.batches import RowView
from vidgen.services.batch_support import BatchContext, load_batch, load_template
from vidgen.services.errors import BatchNotFoundError, StateConflictError
from vidgen.services.speech_cache import speech_key
from vidgen.services.spellings import EDITABLE
from vidgen.services.spoken_text import spoken_text
from vidgen.services.storage_cleanup import delete_stored


@dataclass(frozen=True)
class RowVoice:
    """Whether the name of a row can be heard."""

    row_number: int
    ready: bool


class VoicePreviews:
    """Requests, finds and opens the audio of waiting rows."""

    def __init__(self, ctx: BatchContext) -> None:
        self._ctx = ctx

    def request(self, batch_id: UUID, numbers: list[int], *, again: bool) -> list[RowVoice]:
        """Queue the rows that have no audio; with ``again`` replace the audio they have."""
        if not self._ctx.voice_preview:
            raise StateConflictError(StateConflictError.VOICES_UNAVAILABLE)
        with self._ctx.uow() as uow:
            if load_batch(uow, batch_id).status not in EDITABLE:
                raise StateConflictError(StateConflictError.INVALID_STATE)
            rows = self._rows(uow, batch_id, numbers)
        if again:
            delete_stored(self._ctx.storage, [key for _, key in rows])
        missing = [row.id for row, key in rows if not self._ctx.storage.exists(key)]
        if missing:
            self._ctx.queue.enqueue_voices(batch_id, missing)
        return self._states(rows)

    def ready(self, batch_id: UUID, numbers: list[int]) -> list[RowVoice]:
        """The state of each row that can be listened to, in the order asked."""
        with self._ctx.uow() as uow:
            rows = self._rows(uow, batch_id, numbers)
        return self._states(rows)

    def open(self, batch_id: UUID, number: int) -> BinaryIO:
        """The audio of one row, or not found."""
        with self._ctx.uow() as uow:
            rows = self._rows(uow, batch_id, [number])
        try:
            return self._ctx.storage.open(rows[0][1])
        except (IndexError, FileNotFoundError):
            raise BatchNotFoundError from None

    def _states(self, rows: list[tuple[RowView, str]]) -> list[RowVoice]:
        return [RowVoice(row.row_number, self._ctx.storage.exists(key)) for row, key in rows]

    def _rows(
        self, uow: UnitOfWork, batch_id: UUID, numbers: list[int]
    ) -> list[tuple[RowView, str]]:
        """Waiting rows with their storage key; the preview row is heard in the preview."""
        batch = load_batch(uow, batch_id)
        template_key = load_template(uow, batch.template_id).video_key
        found = []
        for number in dict.fromkeys(numbers):
            row = uow.batches.get_row(batch_id, number)
            if row is None or row.status != "QUEUED" or row.id == batch.preview.row_id:
                continue
            words = spoken_text(
                effective_spoken_name(row.name, row.spoken_name), self._ctx.spoken_suffix
            )
            found.append((row, speech_key(batch_id, row.id, template_key, words)))
        return found
