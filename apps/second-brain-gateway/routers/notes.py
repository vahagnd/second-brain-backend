import logging
from typing import Annotated, Literal

from dependencies.services import NoteServiceDependency
from dependencies.user import CurrentUserDependency
from fastapi import APIRouter, Query, status
from models.note import (
    Note,
    NoteCreate,
    NoteListDuplicateResponse,
    NoteListResponse,
    NoteWithScore,
)
from settings import pagination_settings, similarity_search_settings

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/notes",
    tags=["notes"],
    responses={
        401: {"description": "Unauthenticated"},
        403: {"description": "Forbidden - insufficient permissions"},
    },
)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "A similar note already exists", "model": NoteListDuplicateResponse}},
)
def create_note(
    current_user: CurrentUserDependency,
    note_service: NoteServiceDependency,
    note_create: NoteCreate,
) -> Note:
    """Create a new note unless a semantically similar one already exists."""
    note = note_service.create(current_user, note_create.content)
    logger.info("Note created: id=%s user_id=%s", note.id, note.user_id)
    return Note.model_validate(note)


@router.get("", status_code=status.HTTP_200_OK)
def list_notes(  # noqa: PLR0913
    current_user: CurrentUserDependency,
    note_service: NoteServiceDependency,
    search: str | None = None,
    search_type: Literal["like", "semantic"] = "semantic",
    top_k: Annotated[
        int,
        Query(gt=0, description="Only used with semantic search."),
    ] = similarity_search_settings.top_k,
    sort_by: Literal["id", "content", "created_at", "updated_at"] = "id",
    order_by: Literal["asc", "desc"] = "desc",
    page: Annotated[int, Query(gt=0, description="Page number (1-based).")] = 1,
    limit: Annotated[int, Query(gt=0, description="Number of items per page.")] = pagination_settings.limit,
) -> NoteListResponse:
    """List notes with sorting and pagination.

    If a search query is provided, uses semantic or LIKE search.
    Sorting and pagination are applied to all result sets.
    """
    result = note_service.list_page(current_user, search, search_type, top_k, sort_by, order_by, page, limit)
    if result.scores is not None:
        items = [NoteWithScore.from_scored(note, result.scores[note.id]) for note in result.items]
    else:
        items = [Note.model_validate(note) for note in result.items]
    logger.info(
        "List notes: user_id=%s search_type=%s query=%r total=%s",
        current_user.id,
        search_type if search else None,
        search,
        result.total,
    )
    return NoteListResponse(
        total=result.total,
        search_type=search_type if search else None,
        page=page,
        limit=limit,
        pages=result.pages,
        items=items,
    )


@router.get(
    "/{note_id}",
    status_code=status.HTTP_200_OK,
    responses={404: {"description": "Note not found"}},
)
def get_note(
    current_user: CurrentUserDependency,
    note_service: NoteServiceDependency,
    note_id: int,
) -> Note:
    """Get a single note by its ID."""
    note = note_service.get(current_user, note_id)
    logger.info("Got note: id=%s user_id=%s", note_id, current_user.id)
    return Note.model_validate(note)


@router.delete(
    "/{note_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"description": "Note not found"}},
)
def delete_note(
    current_user: CurrentUserDependency,
    note_service: NoteServiceDependency,
    note_id: int,
) -> None:
    """Delete a note by its ID."""
    note_service.delete(current_user, note_id)
    logger.info("Note deleted: id=%s user_id=%s", note_id, current_user.id)
