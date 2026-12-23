"""Voices first: speak every waiting name, then give the memory to the lip sync.

The voice and lip sync models do not comfortably fit a 24 GB Mac together. The first row that
needs speech also speaks the waiting rows and then the voice model is unloaded. The audio is
only a cache: a missing file is spoken again, so retries and restarts need no special case.
The files hold names, so they are removed with their row or their batch.
"""

from __future__ import annotations

import hashlib
import logging
import shutil
import wave
from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import UUID

from vidgen.domain.codes import DomainError
from vidgen.domain.validation import effective_spoken_name
from vidgen.ports import Storage, VoiceCloner
from vidgen.ports.rows import RowJob, RowUpdate, WaitingSpeaker, WaitingSpeakerStore
from vidgen.services.render_support import is_silent
from vidgen.services.spoken_text import spoken_text
from vidgen.services.storage_cleanup import delete_stored

# One pass runs inside one row job, which has a time limit; a long batch gets several passes.
ROWS_PER_PASS = 25
KEY_DIGITS = 16

logger = logging.getLogger(__name__)


def spoken_words(job: RowJob, suffix: str) -> str:
    """What the voice says for this row."""
    return spoken_text(effective_spoken_name(job.name, job.spoken_name), suffix)


def speech_folder(batch_id: UUID) -> str:
    """Where a batch's prepared audio is kept."""
    return f"speech/{batch_id}"


def drop_speech(storage: Storage, batch_id: UUID) -> None:
    """Remove the prepared audio of a batch; a failure is logged, not raised."""
    try:
        storage.delete_speech_folder(speech_folder(batch_id))
    except (OSError, DomainError):
        logger.error("prepared speech could not be deleted", extra={"batch_id": str(batch_id)})


def speech_key(batch_id: UUID, row_id: UUID, template_key: str, text: str) -> str:
    """One file per row, voice sample and words: an edited name is spoken again."""
    digest = hashlib.sha256(f"{template_key}\0{text}".encode()).hexdigest()[:KEY_DIGITS]
    return f"{speech_folder(batch_id)}/{row_id}-{digest}.wav"


def _seconds(path: Path) -> float:
    with wave.open(str(path), "rb") as handle:
        return handle.getnframes() / handle.getframerate()


def _nothing() -> None:
    return None


class VoicesFirst:
    """Prepares the speech of waiting rows and hands each row its audio."""

    def __init__(
        self,
        *,
        storage: Storage,
        store: WaitingSpeakerStore,
        voice: VoiceCloner,
        suffix: str,
        before: Callable[[], None] = _nothing,
        after: Callable[[], None] = _nothing,
        page: int = ROWS_PER_PASS,
        ahead: bool = True,
    ) -> None:
        self._storage = storage
        self._store = store
        self._voice = voice
        self._suffix = suffix
        self._before = before  # makes room: unload the lip sync
        self._after = after  # unload the voice
        self._page = page
        self._ahead = ahead  # False: only use audio a person asked to hear, prepare nothing

    def for_row(self, job: RowJob, *, fresh: bool = False) -> Callable[[str, Path, Path], float]:
        """A stand-in for ``VoiceCloner.synthesize`` for one row.

        ``fresh`` is for a preview: the name is spoken anew and that audio is kept, so the row's
        video says exactly what was approved.
        """
        speak = self._speak_fresh if fresh else self.speech_for
        return partial(speak, job.batch_id, job.row_id, job.template.video_key)

    def speech_for(
        self,
        batch_id: UUID,
        row_id: UUID,
        template_key: str,
        text: str,
        sample: Path,
        out: Path,
    ) -> float:
        """Write the row's speech to ``out`` and return its length in seconds."""
        key = speech_key(batch_id, row_id, template_key, text)
        if self._storage.exists(key):
            with self._storage.open(key) as source, out.open("wb") as target:
                shutil.copyfileobj(source, target)
            return _seconds(out)
        seconds = self._voice.synthesize(text, sample, out)
        if not self._ahead:
            return seconds
        self._keep(key, out, seconds)
        self._speak_waiting(batch_id, template_key, sample)
        return seconds

    def _speak_fresh(
        self,
        batch_id: UUID,
        row_id: UUID,
        template_key: str,
        text: str,
        sample: Path,
        out: Path,
    ) -> float:
        key = speech_key(batch_id, row_id, template_key, text)
        seconds = self._voice.synthesize(text, sample, out)
        self._storage.delete(key)  # an earlier preview; a second write would get another name
        self._keep(key, out, seconds)
        return seconds

    def speak_rows(self, batch_id: UUID, row_ids: Sequence[UUID]) -> None:
        """Speak waiting rows that have no audio yet, so a person can listen before the render."""
        rows = self._store.waiting_speakers(batch_id, len(row_ids), row_ids)
        job = self._store.preview_job(batch_id, rows[0].row_id) if rows else None
        if job is None or not job.template.consent_confirmed:
            return
        waiting = self._unspoken(batch_id, job.template.video_key, rows)
        if not waiting:
            return
        with TemporaryDirectory(prefix="vidgen-voice-") as folder:
            sample = Path(folder) / "template.mp4"
            with (
                self._storage.open(job.template.video_key) as source,
                sample.open("wb") as target,
            ):
                shutil.copyfileobj(source, target)
            try:
                self._before()
                self._speak_each(waiting, sample)
            finally:
                self._after()

    def forget_finished(self, job: RowJob, update: RowUpdate, *, batch_done: bool) -> None:
        """A finished row needs no audio; a row that will be retried keeps it."""
        if batch_done:
            self.forget_batch(job.batch_id)
        elif update.status != "QUEUED":
            self.forget_row(job)

    def forget_row(self, job: RowJob) -> None:
        """Remove the audio of one row, so that the next attempt speaks the name anew."""
        words = spoken_words(job, self._suffix)
        key = speech_key(job.batch_id, job.row_id, job.template.video_key, words)
        delete_stored(self._storage, [key])

    def forget_batch(self, batch_id: UUID) -> None:
        """Remove whatever is left of a finished or deleted batch."""
        drop_speech(self._storage, batch_id)

    def _keep(self, key: str, path: Path, seconds: float) -> None:
        if seconds <= 0 or is_silent(path):
            return  # not worth keeping: the row speaks it again and reports the failure
        with path.open("rb") as handle:
            self._storage.write(key, handle)

    def _speak_waiting(self, batch_id: UUID, template_key: str, sample: Path) -> None:
        """Prepare the next rows; nothing here may fail the row that is being rendered."""
        try:
            rows = self._store.waiting_speakers(batch_id, self._page)
            waiting = self._unspoken(batch_id, template_key, rows)
            if waiting:
                self._before()
                self._speak_each(waiting, sample)
        except Exception as exc:
            logger.warning("voices not prepared", extra={"error_type": type(exc).__name__})
        finally:
            self._after()

    def _unspoken(
        self, batch_id: UUID, template_key: str, rows: Sequence[WaitingSpeaker]
    ) -> list[tuple[str, str]]:
        """(storage key, words) of the rows that have no audio yet."""
        waiting = []
        for row in rows:
            text = spoken_text(effective_spoken_name(row.name, row.spoken_name), self._suffix)
            key = speech_key(batch_id, row.row_id, template_key, text)
            if not self._storage.exists(key):
                waiting.append((key, text))
        return waiting

    def _speak_each(self, waiting: list[tuple[str, str]], sample: Path) -> None:
        with TemporaryDirectory(prefix="vidgen-voice-") as folder:
            out = Path(folder) / "speech.wav"
            for key, text in waiting:
                try:
                    self._keep(key, out, self._voice.synthesize(text, sample, out))
                except Exception as exc:  # that row tries again itself and reports it
                    logger.warning(
                        "a voice was not prepared", extra={"error_type": type(exc).__name__}
                    )
