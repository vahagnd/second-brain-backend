from sqlalchemy import select, text
from sqlalchemy.orm import Session

from second_brain_db.db.models import TEXT_SEARCH_CONFIG, Note

# Hybrid search SQL fragments. Only these constants are interpolated into the query; user input is always bound.
_USER_FILTER = "AND user_id = :user_id"

_KEYWORD_CTE = f"""
keyword AS (
    SELECT id, row_number() OVER (
        ORDER BY (content ILIKE :pattern) DESC,
                 ts_rank_cd(content_tsv, websearch_to_tsquery('{TEXT_SEARCH_CONFIG}', :query)) DESC,
                 created_at DESC
    ) AS rank
    FROM notes
    WHERE (content_tsv @@ websearch_to_tsquery('{TEXT_SEARCH_CONFIG}', :query) OR content ILIKE :pattern)
      {{user_filter}}
    ORDER BY rank
    LIMIT :candidates
)"""  # noqa: S608 - only the TEXT_SEARCH_CONFIG constant is interpolated

_SEMANTIC_CTE = """
semantic AS (
    SELECT id, row_number() OVER (ORDER BY embedding <=> CAST(:embedding AS vector)) AS rank
    FROM notes
    WHERE embedding IS NOT NULL
      AND 1 - (embedding <=> CAST(:embedding AS vector)) >= :min_score
      {user_filter}
    ORDER BY rank
    LIMIT :candidates
)"""

_EMPTY_SEMANTIC_CTE = """
semantic AS (
    SELECT CAST(NULL AS integer) AS id, CAST(NULL AS bigint) AS rank WHERE false
)"""

_FUSION_SELECT = """
SELECT COALESCE(k.id, s.id) AS id,
       COALESCE(CAST(:keyword_weight AS double precision) / (:rrf_k + k.rank), 0)
         + COALESCE(CAST(:semantic_weight AS double precision) / (:rrf_k + s.rank), 0) AS score,
       k.rank IS NOT NULL AS keyword_match,
       s.rank IS NOT NULL AS semantic_match
FROM keyword k
FULL OUTER JOIN semantic s ON k.id = s.id
ORDER BY score DESC, id DESC"""


def _like_pattern(query: str) -> str:
    r"""Build an ILIKE substring pattern that matches the query literally.

    Parameters
    ----------
    query : str
        Raw user search string.

    Returns
    -------
    str
        Pattern with ``\``, ``%`` and ``_`` escaped (Postgres' default LIKE escape is ``\``), wrapped in ``%``.
    """
    escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


class NoteRepository:
    def __init__(self, session: Session) -> None:
        """Initialize the NoteRepository with a SQLAlchemy session."""
        self.session = session

    def add(self, user_id: int, content: str, embedding: list[float] | None = None) -> Note:
        """Add a new note with the given content and optional embedding."""
        note = Note(user_id=user_id, content=content, embedding=embedding)
        self.session.add(note)
        self.session.commit()
        self.session.refresh(note)
        return note

    def get_all(self, user_id: int | None) -> list[Note]:
        """Get all notes.

        If user_id is provided, only return notes for that user.
        If user_id is None, return all notes.
        """
        stmt = select(Note).order_by(Note.created_at.desc())
        if user_id is not None:
            stmt = stmt.where(Note.user_id == user_id)
        result = self.session.execute(stmt)
        return result.scalars().all()

    def get_one_or_none(self, user_id: int | None, note_id: int) -> Note | None:
        """Get a single note by its ID, or return None if it doesn't exist.

        If user_id is provided, only return the note if it belongs to that user.
        If user_id is None, ignore user ownership.
        """
        stmt = select(Note).where(Note.id == note_id)
        if user_id is not None:
            stmt = stmt.where(Note.user_id == user_id)
        result = self.session.execute(stmt)
        return result.scalars().first()

    def delete(self, user_id: int | None, note_id: int) -> bool:
        """Delete a note by its ID. Returns True if the note was deleted, False if it didn't exist.

        If user_id is provided, only delete the note if it belongs to that user.
        If user_id is None, ignore user ownership.
        """
        note = self.get_one_or_none(user_id, note_id)
        if not note:
            return False
        self.session.delete(note)
        self.session.commit()
        return True

    def search_by_content(self, user_id: int | None, query: str) -> list[Note]:
        """Search for notes whose content contains the given query string literally (case-insensitive).

        If user_id is provided, only search within notes that belong to that user.
        If user_id is None, search across all notes.
        """
        stmt = select(Note).where(Note.content.ilike(_like_pattern(query))).order_by(Note.created_at.desc())
        if user_id is not None:
            stmt = stmt.where(Note.user_id == user_id)
        result = self.session.execute(stmt)
        return result.scalars().all()

    def search_by_embedding(
        self,
        user_id: int | None,
        query_embedding: list[float],
        top_k: int = 5,
        threshold: float | None = None,
    ) -> list[tuple[Note, float]]:
        """Search for notes by cosine similarity of their embeddings, computed in Postgres with pgvector.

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
        list[tuple[Note, float]]
            Notes and their similarity scores, ranked by cosine similarity (descending).
        """
        distance = Note.embedding.cosine_distance(query_embedding)
        similarity = (1 - distance).label("similarity")
        stmt = select(Note, similarity).where(Note.embedding.is_not(None)).order_by(distance).limit(top_k)
        if user_id is not None:
            stmt = stmt.where(Note.user_id == user_id)
        if threshold is not None:
            stmt = stmt.where(1 - distance >= threshold)
        result = self.session.execute(stmt)
        return [(note, float(score)) for note, score in result.all()]

    def search_hybrid(  # noqa: PLR0913
        self,
        user_id: int | None,
        query: str,
        query_embedding: list[float] | None,
        candidates: int,
        rrf_k: int,
        keyword_weight: float,
        semantic_weight: float,
        semantic_min_score: float,
    ) -> list[tuple[Note, float, list[str]]]:
        """Search notes with keyword and semantic retrieval fused by weighted Reciprocal Rank Fusion.

        The keyword list matches full-text (``websearch_to_tsquery``) or literal substring (ILIKE) hits, with
        substring hits ranked first. The semantic list holds the nearest embeddings above ``semantic_min_score``.
        Each note scores ``sum(weight / (rrf_k + rank))`` over the lists it appears in.

        Parameters
        ----------
        user_id : int | None
            Restrict the search to this user's notes; None searches all notes.
        query : str
            Raw search string.
        query_embedding : list[float] | None
            Embedding of the query; None runs the keyword retriever only.
        candidates : int
            Number of candidates taken from each retriever before fusion.
        rrf_k : int
            RRF rank constant.
        keyword_weight : float
            RRF weight of the keyword list.
        semantic_weight : float
            RRF weight of the semantic list.
        semantic_min_score : float
            Minimum cosine similarity for a semantic candidate.

        Returns
        -------
        list[tuple[Note, float, list[str]]]
            Notes with their fused score and the retrievers that matched them (``"keyword"``, ``"semantic"``),
            best first.
        """
        user_filter = _USER_FILTER if user_id is not None else ""
        semantic_cte = _SEMANTIC_CTE if query_embedding is not None else _EMPTY_SEMANTIC_CTE
        sql = (
            "WITH"
            + _KEYWORD_CTE.format(user_filter=user_filter)
            + ","
            + semantic_cte.format(user_filter=user_filter)
            + _FUSION_SELECT
        )
        params = {
            "query": query,
            "pattern": _like_pattern(query),
            "user_id": user_id,
            "embedding": str(query_embedding) if query_embedding is not None else None,
            "min_score": semantic_min_score,
            "candidates": candidates,
            "rrf_k": rrf_k,
            "keyword_weight": keyword_weight,
            "semantic_weight": semantic_weight,
        }
        rows = self.session.execute(text(sql), params).all()
        if not rows:
            return []

        notes = self.session.execute(select(Note).where(Note.id.in_([row.id for row in rows]))).scalars().all()
        notes_by_id = {note.id: note for note in notes}
        return [
            (
                notes_by_id[row.id],
                float(row.score),
                [name for name, hit in (("keyword", row.keyword_match), ("semantic", row.semantic_match)) if hit],
            )
            for row in rows
            if row.id in notes_by_id
        ]
