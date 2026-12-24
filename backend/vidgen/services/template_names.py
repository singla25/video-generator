"""A template's dropdown name: unique, and separate from the word to replace."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from uuid import UUID

from vidgen.domain.display_names import (
    MAX_DISPLAY_NAME_CHARS,
    clean_name,
    name_key,
    suggest_names,
    usable_name,
)
from vidgen.ports import Clock, TemplateRecord
from vidgen.services.audit import ACTOR_ADMIN, UowFactory
from vidgen.services.errors import (
    InvalidInputError,
    TemplateNameTakenError,
    TemplateNotFoundError,
)

MAX_WORD_CHARS = 200  # the word to replace: size of its database column


@dataclass(frozen=True)
class NameCheck:
    """Whether a name is free and, if not, some free ones."""

    available: bool
    suggestions: list[str]


def checked_word(raw: str) -> str:
    """The trimmed word to replace, or InvalidInputError if it is missing or too long."""
    word = raw.strip()
    if not 0 < len(word) <= MAX_WORD_CHARS:
        raise InvalidInputError("original_name is missing or too long")
    return word


def checked_display_name(raw: str) -> str:
    """The cleaned name, or InvalidInputError."""
    name = clean_name(raw)
    if not usable_name(name, MAX_DISPLAY_NAME_CHARS):
        raise InvalidInputError("display_name is empty, too long or has control characters")
    return name


def check_name(
    name: str, templates: Iterable[TemplateRecord], own_id: UUID | None = None
) -> NameCheck:
    """Compare with what every other template shows in the dropdown."""
    taken = [t.label for t in templates if t.id != own_id]
    if name_key(name) not in {name_key(other) for other in taken}:
        return NameCheck(True, [])
    return NameCheck(False, suggest_names(clean_name(name), taken))


def require_free(
    name: str, templates: Iterable[TemplateRecord], own_id: UUID | None = None
) -> None:
    """Raise TemplateNameTakenError if another template shows this name."""
    if not check_name(name, templates, own_id).available:
        raise TemplateNameTakenError


def rename_template(
    uow_of: UowFactory, clock: Clock, template_id: UUID, raw: str
) -> TemplateRecord:
    """Store a new dropdown name for one template."""
    name = checked_display_name(raw)
    with uow_of() as uow:
        template = uow.templates.get(template_id, lock=True)
        if template is None or template.deleted:
            raise TemplateNotFoundError
        require_free(name, uow.templates.list(), template_id)
        template.display_name = name
        uow.templates.save(template)
        uow.audit.add(
            campaign_id=uow.campaign_id,
            actor=ACTOR_ADMIN,
            action="TEMPLATE_RENAMED",
            at=clock.now(),
            details={"template_id": str(template_id)},
        )
        uow.commit()
        return template
