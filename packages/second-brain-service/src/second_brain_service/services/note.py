"""Note service: create with duplicate detection, list/search, get and delete."""

import logging
import math
from dataclasses import dataclass
from typing import Literal

from second_brain_db.db.models import Note, User
from second_brain_db.repository.note import NoteRepository
from second_brain_db.schemas import NoteCreateSchema

from second_brain_service.exceptions import DuplicateNoteError, NotFoundError
from second_brain_service.services.embedding import EmbeddingService
from second_brain_service.services.user import ADMIN_ROLE
from second_brain_service.utils.pagination import sort_and_paginate
from second_brain_service.utils.vector import cosine_similarity

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class NotePage:
    """One page of notes.

    ``scores`` maps note ID to similarity for semantic search and is None otherwise.
    """

    items: list[Note]
    total: int
    pages: int
    scores: dict[int, float] | None = None


class NoteService:
    """Notes. Admins see and delete every note; other users only their own."""

    def __init__(
        self,
        note_repo: NoteRepository,
        embedding_service: EmbeddingService,
        duplicate_threshold: float,
        duplicate_top_k: int,
    ) -> None:
        """Initialize the service with its repository, the embedder and the duplicate-check limits."""
        self.note_repo = note_repo
        self.embedding_service = embedding_service
        self.duplicate_threshold = duplicate_threshold
        self.duplicate_top_k = duplicate_top_k

    @staticmethod
    def _owner_scope(user: User) -> int | None:
        """Return the ``user_id`` filter for a user: None (all notes) for admins, else their own ID."""
        return None if user.role == ADMIN_ROLE else user.id

    def _rank(
        self,
        owner_id: int | None,
        query_embedding: list[float],
        top_k: int,
        threshold: float | None = None,
    ) -> list[tuple[Note, float]]:
        """Rank the owner's notes by cosine similarity to an embedding, most similar first."""
        scored = [
            (note, cosine_similarity(query_embedding, note.embedding))
            for note in self.note_repo.get_all(user_id=owner_id)
            if note.embedding is not None
        ]
        if threshold is not None:
            scored = [item for item in scored if item[1] >= threshold]
        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:top_k]

    def create(self, user: User, content: str) -> Note:
        """
        Create a note unless a semantically similar one of the user's already exists.

        Parameters
        ----------
        user : User
            Owner of the note.
        content : str
            Note text.

        Returns
        -------
        Note
            The created note, with its embedding stored.

        Raises
        ------
        DuplicateNoteError
            If any of the user's notes scores at or above the duplicate threshold.
        """
        embedding = self.embedding_service.embed(content)
        duplicates = self._rank(user.id, embedding, self.duplicate_top_k, self.duplicate_threshold)
        if duplicates:
            logger.warning("Create note failed: duplicates found: user_id=%s count=%s", user.id, len(duplicates))
            raise DuplicateNoteError(duplicates)
        return self.note_repo.add(NoteCreateSchema(user_id=user.id, content=content, embedding=embedding))

    def list_page(  # noqa: PLR0913
        self,
        user: User,
        search: str | None,
        search_type: Literal["like", "semantic"],
        top_k: int,
        sort_by: str,
        order_by: Literal["asc", "desc"],
        page: int,
        limit: int,
    ) -> NotePage:
        """
        List the notes visible to a user, optionally searched, sorted and paginated.

        Parameters
        ----------
        user : User
            The caller; admins see all notes.
        search : str | None
            Search text, or None to list everything.
        search_type : {"like", "semantic"}
            Substring match or embedding similarity; only used with ``search``.
        top_k : int
            Maximum results of a semantic search.
        sort_by : str
            Column to sort by; ignored for semantic search, which keeps similarity order.
        order_by : {"asc", "desc"}
            Sort direction.
        page : int
            1-based page number.
        limit : int
            Items per page.

        Returns
        -------
        NotePage
            The requested page, the total count, the page count and, for semantic search, the scores.
        """
        owner_id = self._owner_scope(user)
        scores = None
        if search and search_type == "semantic":
            ranked = self._rank(owner_id, self.embedding_service.embed(search), top_k)
            notes = [note for note, _ in ranked]
            scores = {note.id: score for note, score in ranked}
            sort_by = "search"
        elif search:
            notes = self.note_repo.search_by_content(user_id=owner_id, query=search)
        else:
            notes = self.note_repo.get_all(user_id=owner_id)
        page_notes, total = sort_and_paginate(notes, sort_by, order_by, page, limit)
        pages = math.ceil(total / limit) if limit else 1
        return NotePage(items=page_notes, total=total, pages=pages, scores=scores)

    def get(self, user: User, note_id: int) -> Note:
        """
        Get a note visible to the user.

        Parameters
        ----------
        user : User
            The caller; admins can read any note.
        note_id : int
            ID of the note.

        Returns
        -------
        Note
            The note.

        Raises
        ------
        NotFoundError
            If the note does not exist or belongs to another user.
        """
        note = self.note_repo.get_one_or_none(note_id, user_id=self._owner_scope(user))
        if not note:
            logger.warning("Get note failed: not found: note_id=%s user_id=%s", note_id, user.id)
            msg = "Note not found"
            raise NotFoundError(msg)
        return note

    def delete(self, user: User, note_id: int) -> None:
        """
        Delete a note visible to the user.

        Parameters
        ----------
        user : User
            The caller; admins can delete any note.
        note_id : int
            ID of the note.

        Raises
        ------
        NotFoundError
            If the note does not exist or belongs to another user.
        """
        if not self.note_repo.delete(note_id, user_id=self._owner_scope(user)):
            logger.warning("Delete note failed: not found: note_id=%s user_id=%s", note_id, user.id)
            msg = "Note not found"
            raise NotFoundError(msg)
