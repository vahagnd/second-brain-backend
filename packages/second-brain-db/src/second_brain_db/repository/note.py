"""Note repository."""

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
