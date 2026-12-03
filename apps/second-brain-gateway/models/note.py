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


class NoteWithScore(Note):
    score: float


class NoteSearchResult(NoteWithScore):
    matched_by: list[Literal["keyword", "semantic"]]


class NoteListResponse(BaseModel):
    total: int
    search_type: Literal["hybrid", "semantic", "like"] | None = None
    page: int | None = None
    limit: int | None = None
    pages: int | None = None
    items: list[NoteSearchResult] | list[NoteWithScore] | list[Note]


class NoteListDuplicateResponse(BaseModel):
    message: str
    similar_notes: list[NoteWithScore]
