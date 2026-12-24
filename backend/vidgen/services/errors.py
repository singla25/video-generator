"""Service-level exceptions. The API layer maps them to HTTP statuses."""

from __future__ import annotations

from vidgen.domain.codes import DomainError, FailureCode
from vidgen.ports.models import TemplateNameTakenError


class TemplateNotFoundError(Exception):
    """The requested template does not exist."""


class InvalidInputError(Exception):
    """A request value is missing or unusable (maps to VALIDATION_ERROR)."""


class PreconditionError(DomainError):
    """The action is not possible in the current state (maps to HTTP 409)."""

    def __init__(self, code: FailureCode) -> None:
        super().__init__(code)


class TemplateInUseError(Exception):
    """A batch is still making videos from the template (maps to HTTP 409)."""

    CODE = "TEMPLATE_IN_USE"

    def __init__(self, batches: int) -> None:
        self.code = self.CODE
        noun = "batch" if batches == 1 else "batches"
        self.message = (
            f"This template is making videos for {batches} {noun}. "
            "Wait for them to finish, or cancel them first."
        )
        super().__init__(self.message)


class BatchNotFoundError(TemplateNotFoundError):
    """The requested batch (or row, or file) does not exist."""


class VideoNotFoundError(TemplateNotFoundError):
    """The requested video does not exist or was removed for good."""


class ProviderChoiceError(Exception):
    """A render provider cannot be chosen or used (maps to HTTP 422 or 409)."""

    UNKNOWN_PROVIDER = "UNKNOWN_PROVIDER"
    PROVIDER_NOT_READY = "PROVIDER_NOT_READY"
    PROVIDER_NOT_ALLOWED = "PROVIDER_NOT_ALLOWED"
    PROVIDER_OVER_CREDIT = "PROVIDER_OVER_CREDIT"

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


class StateConflictError(Exception):
    """The action does not fit the batch's current state (maps to HTTP 409)."""

    INVALID_STATE = "INVALID_STATE"
    PREVIEW_NOT_READY = "PREVIEW_NOT_READY"
    PREVIEW_NOT_APPROVED = "PREVIEW_NOT_APPROVED"
    SPELLING_NOT_CONFIRMED = "SPELLING_NOT_CONFIRMED"
    TEMPLATE_CHANGED = "TEMPLATE_CHANGED"
    PREVIEW_ROW_SPELLING = "PREVIEW_ROW_SPELLING"
    ROW_BUSY = "ROW_BUSY"
    ROW_ID_TAKEN = "ROW_ID_TAKEN"
    VOICES_UNAVAILABLE = "VOICES_UNAVAILABLE"

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(code)


class TemplateBusyError(StateConflictError):
    """The name slot is locked while a batch using the template can still render (409)."""

    CODE = "TEMPLATE_BUSY"

    def __init__(self) -> None:
        super().__init__(self.CODE)


__all__ = [
    "BatchNotFoundError",
    "InvalidInputError",
    "PreconditionError",
    "ProviderChoiceError",
    "StateConflictError",
    "TemplateBusyError",
    "TemplateInUseError",
    "TemplateNameTakenError",
    "TemplateNotFoundError",
    "VideoNotFoundError",
]
