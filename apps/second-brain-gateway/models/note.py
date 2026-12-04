import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class NoteCreate(BaseModel):
    content: str

    model_config = ConfigDict(extra="forbid")


class Note(BaseModel):
    id: int
    content: str
    created_at: datetime.datetime
    updated_at: datetime.datetime
    user_id: int

    model_config = ConfigDict(from_attributes=True)


class NoteWithScore(Note):
    score: float

    @classmethod
    def from_scored(cls, note: object, score: float) -> "NoteWithScore":
        """Build from an ORM note and its similarity score."""
        return cls(**Note.model_validate(note).model_dump(), score=score)


class NoteListResponse(BaseModel):
    total: int
    search_type: Literal["like", "semantic"] | None = None
    page: int | None = None
    limit: int | None = None
    pages: int | None = None
    items: list[Note] | list[NoteWithScore]


class NoteListDuplicateResponse(BaseModel):
    message: str
    similar_notes: list[NoteWithScore]
