"""A deleted template is kept only while a batch still refers to it."""

from __future__ import annotations

from uuid import UUID

from vidgen.ports import UnitOfWork


def template_file_keys(uow: UnitOfWork, template_id: UUID, video_key: str) -> list[str]:
    """Every stored file the template owns."""
    return [video_key, *uow.templates.consent_file_keys(template_id)]


def drop_unused_template(uow: UnitOfWork, template_id: UUID) -> list[str]:
    """Remove a deleted template no batch refers to; returns the files to delete after commit."""
    template = uow.templates.get(template_id, lock=True)
    if template is None or not template.deleted or uow.templates.batch_count(template_id):
        return []
    keys = template_file_keys(uow, template_id, template.video_key)
    uow.templates.delete(template_id)
    return keys
