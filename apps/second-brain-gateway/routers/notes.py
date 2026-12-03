import logging
import math
from typing import Annotated, Literal

from dependencies.embedding import EmbeddingServiceDependency
from dependencies.repositories import NoteRepositoryDependency
from dependencies.user import CurrentUserDependency
from fastapi import APIRouter, HTTPException, Query, status
from models.note import (
    Note,
    NoteCreate,
    NoteListDuplicateResponse,
    NoteListResponse,
    NoteSearchResult,
    NoteWithScore,
)
from second_brain_db.db.models import Note as NoteOrm
from settings import hybrid_search_settings, pagination_settings, similarity_search_settings
from utils.pagination import sort_and_paginate

logger = logging.getLogger(__name__)

SearchType = Literal["hybrid", "semantic", "like"]


def _to_note(note: NoteOrm) -> Note:
    """Convert an ORM note into the API ``Note`` schema.

    Parameters
    ----------
    note : NoteOrm
        ORM note row.

    Returns
    -------
    Note
        API representation of the note.
    """
    return Note(
        id=note.id,
        content=note.content,
        created_at=note.created_at,
        updated_at=note.updated_at,
        user_id=note.user_id,
    )


def _list_response(
    items: list[Note],
    total: int,
    page: int,
    limit: int,
    search_type: SearchType | None,
) -> NoteListResponse:
    """Build a paginated ``NoteListResponse``.

    Parameters
    ----------
    items : list[Note]
        Notes on the requested page (``Note``, ``NoteWithScore`` or ``NoteSearchResult``).
    total : int
        Total number of results before pagination.
    page : int
        1-based page number.
    limit : int
        Page size.
    search_type : SearchType | None
        Search type used, or None for a plain listing.

    Returns
    -------
    NoteListResponse
        Response with page metadata.
    """
    pages = math.ceil(total / limit) if limit else 1
    return NoteListResponse(total=total, search_type=search_type, page=page, limit=limit, pages=pages, items=items)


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
    notes_repo: NoteRepositoryDependency,
    embedding_service: EmbeddingServiceDependency,
    note_create: NoteCreate,
) -> Note:
    """Create a new note in db."""
    # Generate embedding from note content
    embedding = embedding_service.embed(note_create.content)

    user_id = current_user.id
    # Check for semantic duplicates before creating the note
    duplicates = notes_repo.search_by_embedding(
        user_id=user_id,
        query_embedding=embedding,
        top_k=similarity_search_settings.top_k,
        threshold=similarity_search_settings.threshold,
    )

    if duplicates:
        logger.warning("Create note failed: duplicates found: user_id=%s count=%s", user_id, len(duplicates))
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=NoteListDuplicateResponse(
                message="One or more similar notes already exist",
                similar_notes=[NoteWithScore(**_to_note(note).model_dump(), score=score) for note, score in duplicates],
            ).model_dump(mode="json"),
        )

    # Add note with embedding
    note = notes_repo.add(user_id=current_user.id, content=note_create.content, embedding=embedding)
    logger.info("Note created: id=%s user_id=%s", note.id, note.user_id)
    return _to_note(note)


@router.get("", status_code=status.HTTP_200_OK)
def list_notes(  # noqa: PLR0913
    current_user: CurrentUserDependency,
    notes_repo: NoteRepositoryDependency,
    embedding_service: EmbeddingServiceDependency,
    search: str | None = None,
    search_type: SearchType = "hybrid",
    top_k: Annotated[
        int,
        Query(gt=0, description="Only used with semantic search. Hybrid search uses HYBRID_SEARCH_CANDIDATES."),
    ] = similarity_search_settings.top_k,
    sort_by: Annotated[
        Literal["id", "content", "created_at", "updated_at"],
        Query(description="Ignored by hybrid and semantic search, which sort by score."),
    ] = "id",
    order_by: Literal["asc", "desc"] = "desc",
    page: Annotated[int, Query(gt=0, description="Page number (1-based).")] = 1,
    limit: Annotated[int, Query(gt=0, description="Number of items per page.")] = pagination_settings.limit,
) -> NoteListResponse:
    """List notes with sorting and pagination.

    If a search query is provided, uses hybrid (default), semantic or LIKE search.
    Hybrid and semantic results are sorted by score; sorting and pagination apply to every result set.
    """
    # Admin users can see all notes, regular users can only see their own notes
    user_id = None if current_user.role == "admin" else current_user.id

    if search and search_type == "hybrid":
        settings = hybrid_search_settings
        # Very short queries carry too little meaning for embeddings: run keyword-only
        use_semantic = len(search.strip()) >= settings.min_semantic_chars
        hits = notes_repo.search_hybrid(
            user_id=user_id,
            query=search,
            query_embedding=embedding_service.embed(search) if use_semantic else None,
            candidates=settings.candidates,
            rrf_k=settings.rrf_k,
            keyword_weight=settings.keyword_weight,
            semantic_weight=settings.semantic_weight,
            semantic_min_score=settings.semantic_min_score,
        )
        results = [
            NoteSearchResult(**_to_note(note).model_dump(), score=score, matched_by=matched_by)
            for note, score, matched_by in hits
        ]
        page_items, total = sort_and_paginate(results, "search", order_by, page, limit)
        logger.info(
            "Hybrid search: user_id=%s query=%r semantic=%s total=%s",
            current_user.id,
            search,
            use_semantic,
            total,
        )
        return _list_response(page_items, total, page, limit, "hybrid")

    if search and search_type == "semantic":
        similarities = notes_repo.search_by_embedding(
            user_id=user_id,
            query_embedding=embedding_service.embed(search),
            top_k=top_k,
        )
        results = [NoteWithScore(**_to_note(note).model_dump(), score=score) for note, score in similarities]
        page_items, total = sort_and_paginate(results, "search", order_by, page, limit)
        logger.info("Semantic search: user_id=%s query=%r total=%s", current_user.id, search, total)
        return _list_response(page_items, total, page, limit, "semantic")

    if search:
        all_notes = notes_repo.search_by_content(user_id=user_id, query=search)
        page_notes, total = sort_and_paginate(all_notes, sort_by, order_by, page, limit)
        logger.info("LIKE search: user_id=%s query=%r total=%s", current_user.id, search, total)
        return _list_response([_to_note(note) for note in page_notes], total, page, limit, "like")

    # No search — return all notes
    all_notes = notes_repo.get_all(user_id=user_id)
    page_notes, total = sort_and_paginate(all_notes, sort_by, order_by, page, limit)
    logger.info("List notes: user_id=%s total=%s", current_user.id, total)
    return _list_response([_to_note(note) for note in page_notes], total, page, limit, None)


@router.get(
    "/{note_id}",
    status_code=status.HTTP_200_OK,
    responses={404: {"description": "Note not found"}},
)
def get_note(
    current_user: CurrentUserDependency,
    notes_repo: NoteRepositoryDependency,
    note_id: int,
) -> Note | None:
    """Get a single note by its ID."""
    # Admin users can see all notes, regular users can only see their own notes
    user_id = None if current_user.role == "admin" else current_user.id
    note = notes_repo.get_one_or_none(user_id=user_id, note_id=note_id)
    if not note:
        logger.warning("Get note failed: not found: note_id=%s user_id=%s", note_id, current_user.id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
    logger.info("Got note: id=%s user_id=%s", note_id, current_user.id)
    return _to_note(note)


@router.delete(
    "/{note_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"description": "Note not found"}},
)
def delete_note(
    current_user: CurrentUserDependency,
    notes_repo: NoteRepositoryDependency,
    note_id: int,
) -> None:
    """Delete a note by its ID."""
    # Admin users can delete any note, regular users can only delete their own notes
    user_id = None if current_user.role == "admin" else current_user.id
    deleted = notes_repo.delete(user_id=user_id, note_id=note_id)
    if not deleted:
        logger.warning("Delete note failed: not found: note_id=%s user_id=%s", note_id, current_user.id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Note not found")
    logger.info("Note deleted: id=%s user_id=%s", note_id, current_user.id)
