"""Domain errors raised by services; the gateway maps each class to an HTTP status."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from second_brain_db.db.models import Note


class ServiceError(Exception):
    """Base class for service errors.

    Parameters
    ----------
    detail : str
        Short, capitalised, client-safe message.
    """

    def __init__(self, detail: str) -> None:
        """Store the client-safe ``detail`` message."""
        super().__init__(detail)
        self.detail = detail


class NotFoundError(ServiceError):
    """The requested resource does not exist or is not visible to the caller."""


class ConflictError(ServiceError):
    """The request conflicts with the current state (duplicate name, forbidden self-change, ...)."""


class InvalidCredentialsError(ServiceError):
    """A username or password check failed."""


class UnauthenticatedError(ServiceError):
    """The auth token is missing, unknown or expired."""


class DuplicateNoteError(ConflictError):
    """A note with semantically similar content already exists.

    Parameters
    ----------
    similar_notes : list[tuple[Note, float]]
        The similar notes and their similarity scores, most similar first.
    """

    def __init__(self, similar_notes: list[tuple["Note", float]]) -> None:
        """Store the similar notes found."""
        super().__init__("One or more similar notes already exist")
        self.similar_notes = similar_notes
