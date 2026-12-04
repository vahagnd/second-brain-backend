"""Note repository."""

from second_brain_service.utils.vector import cosine_similarity

from second_brain_db.db.models import Note
from second_brain_db.repository.base import BaseRepository
from second_brain_db.schemas import EmptyUpdateSchema, NoteCreateSchema


class NoteRepository(BaseRepository[Note, NoteCreateSchema, EmptyUpdateSchema]):
    """Data access for ``Note`` rows.

    Pass ``user_id`` as a filter to scope reads and deletes to one owner; ``user_id=None`` means all notes.
    """

    model = Note

    def search_by_content(self, user_id: int | None, query: str) -> list[Note]:
        """Search for notes that have content containing the given query string.

        If user_id is provided, only search within notes that belong to that user.
        If user_id is None, search across all notes.
        """
        stmt = self._select(user_id=user_id).where(Note.content.ilike(f"%{query}%")).order_by(Note.created_at.desc())
        result = self.session.execute(stmt)
        return list(result.scalars().all())

    def search_by_embedding(
        self,
        user_id: int | None,
        query_embedding: list[float],
        top_k: int = 5,
        threshold: float | None = None,
    ) -> list[(Note, float)]:
        """Search for notes by semantic similarity using embeddings.

        If user_id is provided, only search within notes that belong to that user.
        If user_id is None, search across all notes.

        Parameters
        ----------
        user_id : int | None
            The ID of the user whose notes to search.
        query_embedding : list[float]
            The embedding vector of the search query.
        top_k : int, optional
            Maximum number of results to return, by default 5.
        threshold : float, optional
            Minimum cosine similarity score to include a note in the results, by default None (no threshold).

        Returns
        -------
        list[(Note, float)]
            List of notes and their similarity scores ranked by cosine similarity (descending).
        """
        all_notes = self.get_all(user_id=user_id)

        # Filter notes that have embeddings
        notes_with_embeddings = [note for note in all_notes if note.embedding is not None]

        if not notes_with_embeddings:
            return []

        # Compute similarity scores
        similarities = [(note, cosine_similarity(query_embedding, note.embedding)) for note in notes_with_embeddings]

        # Filter by threshold if provided
        if threshold is not None:
            similarities = [item for item in similarities if item[1] >= threshold]

        # Sort by similarity (descending)
        similarities.sort(key=lambda x: x[1], reverse=True)

        # Return top N results
        return similarities[:top_k]
