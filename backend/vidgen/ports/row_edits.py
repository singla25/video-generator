"""Port for correcting a single row."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID


@dataclass(frozen=True)
class RowChange:
    """New content and state of an edited row; plaintext here, encrypted by the store."""

    name: str
    voter_id: str
    spoken_name: str | None
    status: str
    failure_code: str | None


class RowEditStore(Protocol):
    """The row-correction part of ``BatchStore``."""

    def voter_id_taken(self, batch_id: UUID, voter_id: str, row_number: int) -> bool:
        """True if another row that is not SKIPPED already has this ID."""
        ...

    def update_row(self, batch_id: UUID, row_number: int, change: RowChange) -> bool:
        """Rewrite a row and forget its result; False if it is being rendered."""
        ...
