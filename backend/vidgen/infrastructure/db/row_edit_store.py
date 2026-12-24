"""``SqlBatchStore`` methods for correcting one row."""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from vidgen.domain.codes import DomainError, FailureCode
from vidgen.ports.row_edits import RowChange

from .models import BatchRow

if TYPE_CHECKING:
    from vidgen.infrastructure.crypto.aesgcm import AesGcmCipher


class RowEditMixin:
    """Row correction on Postgres."""

    _session: Session
    _cipher: AesGcmCipher

    def voter_id_taken(self, batch_id: UUID, voter_id: str, row_number: int) -> bool:
        """True if another row that is not SKIPPED already has this ID."""
        query = select(BatchRow.id).where(
            BatchRow.batch_id == batch_id,
            BatchRow.voter_id_index == self._cipher.blind_index(voter_id),
            BatchRow.row_number != row_number,
            BatchRow.status != "SKIPPED",
        )
        return self._session.execute(query.limit(1)).first() is not None

    def update_row(self, batch_id: UUID, row_number: int, change: RowChange) -> bool:
        """Rewrite the row and forget its result; False if it is being rendered."""
        name_enc = self._cipher.encrypt(change.name)
        spoken = change.spoken_name
        statement = (
            update(BatchRow)
            .where(
                BatchRow.batch_id == batch_id,
                BatchRow.row_number == row_number,
                BatchRow.status != "PROCESSING",
            )
            .values(
                name_enc=name_enc,
                spoken_name_enc=None if spoken is None else self._cipher.encrypt(spoken),
                voter_id_enc=self._cipher.encrypt(change.voter_id),
                voter_id_index=self._cipher.blind_index(change.voter_id),
                key_id=self._cipher.key_id_of(name_enc),
                status=change.status,
                failure_code=change.failure_code,
                attempts=0,
                output_key=None,
                video_deleted_at=None,
                render_seconds=None,
                started_at=None,
                finished_at=None,
            )
            .returning(BatchRow.id)
        )
        try:
            return self._session.execute(statement).scalar_one_or_none() is not None
        except IntegrityError:
            raise DomainError(FailureCode.DUPLICATE_ID) from None
