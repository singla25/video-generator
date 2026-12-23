"""Test doubles for the API tests. Independent of the backend's own fakes (ADR-008)."""

from __future__ import annotations

import io
import threading
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import BinaryIO
from uuid import UUID

from PIL import Image

from vidgen.domain.codes import DomainError, FailureCode
from vidgen.domain.values import Word
from vidgen.infrastructure.storage.local import StorageError
from vidgen.ports.models import VideoInfo

CHUNK = 64 * 1024
VALID_VIDEO = b"FAKEVIDEO" + bytes(2000)
UNSUPPORTED_VIDEO = b"WEBM" + bytes(2000)
DURATION_S = 4.0

# Names and IDs that must never show up in logs, audit entries or error bodies.
CANARY_NAME = "Rajesh Canary-Kumar"
CANARY_ID = "RJ/12/097/CANARY1"


class FakeClock:
    """A settable UTC clock implementing the ``Clock`` port."""

    def __init__(self, start: datetime | None = None) -> None:
        self._now = start or datetime(2026, 10, 18, 9, 0, tzinfo=UTC)

    def now(self) -> datetime:
        """Return the current fake time."""
        return self._now

    def advance(self, **kwargs: float) -> None:
        """Move time forward, e.g. ``advance(minutes=16)``."""
        self._now += timedelta(**kwargs)


class InMemoryStorage:
    """Storage double: never overwrites, counts consumed bytes, can be told to fail."""

    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}
        self.bytes_consumed = 0
        self.fail_writes = False
        self.fail_next = 0  # fail this many writes, then recover
        self.fail_deletes = False
        self._lock = threading.Lock()

    def write(self, key: str, data: BinaryIO) -> str:
        """Store a stream; a taken key gets a ``-2``, ``-3`` suffix."""
        with self._lock:
            if self.fail_writes or self.fail_next > 0:
                self.fail_next = max(0, self.fail_next - 1)
                raise StorageError
            final = key
            number = 1
            while final in self.files:
                number += 1
                stem, dot, ext = key.rpartition(".")
                final = f"{stem}-{number}.{ext}" if dot else f"{key}-{number}"
            buffer = io.BytesIO()
            while chunk := data.read(CHUNK):
                self.bytes_consumed += len(chunk)
                buffer.write(chunk)
            self.files[final] = buffer.getvalue()
            return final

    def open(self, key: str) -> BinaryIO:
        """Open a stored file."""
        if key not in self.files:
            raise FileNotFoundError(key)
        return io.BytesIO(self.files[key])

    def delete(self, key: str) -> None:
        """Delete a stored file (missing keys are fine)."""
        if self.fail_deletes:
            raise StorageError
        self.files.pop(key, None)

    def exists(self, key: str) -> bool:
        """Return True if the key exists."""
        return key in self.files

    def folder_exists(self, folder: str) -> bool:
        """Return True if any stored file lives under ``folder`` (T12 adds this to the port)."""
        return any(key.startswith(folder + "/") for key in self.files)

    def delete_speech_folder(self, folder: str) -> None:
        """Delete the stored audio under ``folder``."""
        for key in [k for k in self.files if k.startswith(folder + "/") and k.endswith(".wav")]:
            del self.files[key]


class FakeJobQueue:
    """JobQueue double: records what would be handed to the workers."""

    def __init__(self) -> None:
        self.previews: list[tuple[UUID, UUID]] = []
        self.rows: list[tuple[UUID, UUID]] = []
        self.spellings: list[UUID] = []  # BL-11: one entry per queued spelling job
        self.voices: list[tuple[UUID, list[UUID]]] = []  # one entry per queued voice job
        self.fail_spellings: Exception | None = None  # raise from enqueue_spellings (queue down)
        self.live: set[UUID] = set()  # rows with a queued job until mark_done()
        # (kind, batch id, row id, queue name or None) for the render-providers routing tests
        self.routed: list[tuple[str, UUID, UUID, str | None]] = []

    def enqueue_preview(self, batch_id: UUID, row_id: UUID, queue_name: str | None = None) -> None:
        """Record a preview render request for one row."""
        self.previews.append((batch_id, row_id))
        self.routed.append(("preview", batch_id, row_id, queue_name))
        self.live.add(row_id)

    def enqueue_rows(
        self, batch_id: UUID, row_ids: list[UUID], queue_name: str | None = None
    ) -> None:
        """Record row render jobs, one entry per row."""
        self.rows.extend((batch_id, row_id) for row_id in row_ids)
        self.routed.extend(("row", batch_id, row_id, queue_name) for row_id in row_ids)
        self.live.update(row_ids)

    def enqueue_spellings(self, batch_id: UUID) -> None:
        """Record a spelling job for the batch (or raise when configured to)."""
        if self.fail_spellings is not None:
            raise self.fail_spellings
        self.spellings.append(batch_id)

    def enqueue_voices(self, batch_id: UUID, row_ids: list[UUID]) -> None:
        """Record a job that speaks the given rows."""
        self.voices.append((batch_id, row_ids))

    def queues_used(self, kind: str = "row") -> set[str | None]:
        """Queue names that received jobs of ``kind`` ("row" or "preview")."""
        return {q for k, _b, _r, q in self.routed if k == kind}

    def depth(self) -> int:
        """Jobs waiting (everything enqueued; the double never consumes)."""
        return len(self.previews) + len(self.rows)

    def has_live_job(self, row_id: UUID) -> bool:
        """True from enqueue until the row is marked done with ``mark_done``."""
        return row_id in self.live

    def mark_done(self, row_id: UUID) -> None:
        """Test helper: simulate a worker finishing (or clearing) the row's job."""
        self.live.discard(row_id)


class ChunkSpyStorage(InMemoryStorage):
    """Storage whose ``open`` returns streams that record how they are read."""

    def __init__(self) -> None:
        super().__init__()
        self.unbounded_reads = 0
        self.read_calls = 0
        self.largest_read = 0

    def open(self, key: str) -> BinaryIO:
        """Open a stream that counts unbounded ``read()`` calls and chunk sizes."""
        spy = self
        inner = io.BytesIO(self.files[key])

        class Stream(io.BytesIO):
            def read(self, size: int | None = -1) -> bytes:
                spy.read_calls += 1
                if size is None or size < 0:
                    spy.unbounded_reads += 1
                else:
                    spy.largest_read = max(spy.largest_read, size)
                return super().read(size)

        return Stream(inner.getvalue())


class FakeVideoProbe:
    """Probe double: decides by the first bytes of the file, never runs ffprobe."""

    def __init__(self) -> None:
        self.calls: list[Path] = []
        self.explode_with: Exception | None = None

    def probe(self, path: Path) -> VideoInfo:
        """Accept ``FAKEVIDEO...`` files, reject ``WEBM...`` and anything else."""
        self.calls.append(path)
        if self.explode_with is not None:
            raise self.explode_with
        head = path.read_bytes()[:9]
        if head.startswith(b"FAKEVIDEO"):
            return VideoInfo("mp4", "h264", "aac", 320, 240, 25.0, DURATION_S, path.stat().st_size)
        if head.startswith(b"WEBM"):
            raise DomainError(FailureCode.UNSUPPORTED_VIDEO)
        raise DomainError(FailureCode.CORRUPT_VIDEO)


class FakeSpeechToText:
    """STT double returning configured words, or raising."""

    def __init__(self, words: list[Word] | None = None) -> None:
        self.words = words if words is not None else []
        self.error: Exception | None = None
        self.calls = 0
        self.hints: list[str | None] = []

    def transcribe(self, audio: Path, hint: str | None = None) -> list[Word]:
        """Return the configured transcript; the hint is recorded."""
        self.calls += 1
        self.hints.append(hint)
        if self.error is not None:
            raise self.error
        return list(self.words)


def word(text: str, start: float, confidence: float = 0.95) -> Word:
    """A 0.4 s word."""
    return Word(text=text, start_s=start, end_s=round(start + 0.4, 6), confidence=confidence)


class FakeStageReporter:
    """StageReporter double: keeps the current stage per batch and records every call.

    ``log`` (optional, shared with other doubles) gets ``stage:<name>`` and ``clear`` entries in
    call order, so tests can check the sequence of the whole pipeline. ``fail_report`` and
    ``fail_clear`` make the matching method raise, like a Redis outage would.
    """

    def __init__(self, log: list[str] | None = None) -> None:
        self.stages: dict[UUID, str] = {}
        self.reports: list[tuple[UUID, str]] = []
        self.cleared: list[UUID] = []
        self.log: list[str] = log if log is not None else []
        self.fail_report: Exception | None = None
        self.fail_clear: Exception | None = None

    def report(self, batch_id: UUID, stage: str) -> None:
        """Remember the stage of the batch (or raise when configured to)."""
        self.log.append(f"stage:{stage}")
        if self.fail_report is not None:
            raise self.fail_report
        self.reports.append((batch_id, stage))
        self.stages[batch_id] = stage

    def current(self, batch_id: UUID) -> str | None:
        """The last reported stage of the batch, or None."""
        return self.stages.get(batch_id)

    def clear(self, batch_id: UUID) -> None:
        """Forget the stage of the batch (or raise when configured to)."""
        self.log.append("clear")
        if self.fail_clear is not None:
            raise self.fail_clear
        self.cleared.append(batch_id)
        self.stages.pop(batch_id, None)


# ---- consent file bytes ---------------------------------------------------------------


def pdf_bytes(extra: bytes = b"") -> bytes:
    """A minimal well-formed PDF (header, one empty page, trailer, EOF marker)."""
    return (
        b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
        b"2 0 obj<</Type/Pages/Kids[3 0 R]/Count 1>>endobj\n"
        b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 10 10]>>endobj\n"
        + extra
        + b"trailer<</Root 1 0 R>>\n%%EOF\n"
    )


def png_bytes() -> bytes:
    """A valid 8x8 PNG."""
    buffer = io.BytesIO()
    Image.new("RGB", (8, 8), (10, 120, 200)).save(buffer, "PNG")
    return buffer.getvalue()


def jpeg_bytes() -> bytes:
    """A valid 16x16 JPEG."""
    buffer = io.BytesIO()
    Image.new("RGB", (16, 16), (200, 120, 10)).save(buffer, "JPEG")
    return buffer.getvalue()
