"""Map service-layer domain errors to HTTP responses."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from models.note import NoteListDuplicateResponse, NoteWithScore
from second_brain_service.exceptions import (
    ConflictError,
    DuplicateNoteError,
    InvalidCredentialsError,
    NotFoundError,
    ServiceError,
    UnauthenticatedError,
)

_STATUS_BY_ERROR: dict[type[ServiceError], int] = {
    NotFoundError: status.HTTP_404_NOT_FOUND,
    ConflictError: status.HTTP_409_CONFLICT,
    InvalidCredentialsError: status.HTTP_401_UNAUTHORIZED,
    UnauthenticatedError: status.HTTP_401_UNAUTHORIZED,
}


async def _service_error_handler(_request: Request, exc: ServiceError) -> JSONResponse:
    """Return ``{"detail": ...}`` with the status mapped from the error class (500 if unmapped)."""
    status_code = next(
        (code for error, code in _STATUS_BY_ERROR.items() if isinstance(exc, error)),
        status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
    headers = {"WWW-Authenticate": "Bearer"} if isinstance(exc, UnauthenticatedError) else None
    return JSONResponse(status_code=status_code, content={"detail": exc.detail}, headers=headers)


async def _duplicate_note_handler(_request: Request, exc: DuplicateNoteError) -> JSONResponse:
    """Return 409 with the similar notes and their scores."""
    detail = NoteListDuplicateResponse(
        message=exc.detail,
        similar_notes=[NoteWithScore.from_scored(note, score) for note, score in exc.similar_notes],
    )
    return JSONResponse(status_code=status.HTTP_409_CONFLICT, content={"detail": detail.model_dump(mode="json")})


def init_exception_handlers(app: FastAPI) -> None:
    """Register the domain-error handlers; Starlette picks the closest class in the error's MRO."""
    app.add_exception_handler(DuplicateNoteError, _duplicate_note_handler)
    app.add_exception_handler(ServiceError, _service_error_handler)
