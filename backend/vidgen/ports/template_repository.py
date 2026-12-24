"""The port for template profiles and their consent records."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Protocol
from uuid import UUID

from vidgen.ports.models import TemplateRecord


class TemplateRepository(Protocol):
    """Persistence for template profiles and their consent records."""

    def get(self, template_id: UUID, *, lock: bool = False) -> TemplateRecord | None:
        """Return the template or None; ``lock`` takes a row lock for the transaction."""
        ...

    def list(self) -> list[TemplateRecord]:
        """Return all templates, oldest first."""
        ...

    def add(self, campaign_id: UUID, template: TemplateRecord) -> None:
        """Persist a new template."""
        ...

    def save(self, template: TemplateRecord) -> None:
        """Persist changes to an existing template."""
        ...

    def add_consent(
        self, campaign_id: UUID, template_id: UUID, file_key: str, content_type: str
    ) -> None:
        """Record a confirmed consent file for a template."""
        ...

    def batch_count(self, template_id: UUID) -> int:
        """How many batches of any status use the template, deleted ones included."""
        ...

    def hide(self, template_id: UUID, at: datetime) -> None:
        """Mark the template deleted while batches still refer to it."""
        ...

    def active_batch_count(self, template_id: UUID) -> int:
        """How many running or paused batches use the template."""
        ...

    def consent_file_keys(self, template_id: UUID) -> Sequence[str]:
        """Storage keys of every consent file recorded for the template."""
        ...

    def delete(self, template_id: UUID) -> None:
        """Delete the template; the database removes its consent records."""
        ...
