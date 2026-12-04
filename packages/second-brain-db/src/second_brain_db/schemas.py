"""Input schemas for repository writes.

Each repository's ``add`` takes a ``*CreateSchema`` and its ``update`` a ``*UpdateSchema``. In an update schema a
field left as ``None`` means "leave unchanged".
"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class _InputSchema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EmptyUpdateSchema(_InputSchema):
    """Update schema for repositories whose rows have no updatable fields."""


class NoteCreateSchema(_InputSchema):
    """Fields for a new note."""

    user_id: int
    content: str
    embedding: list[float] | None = None


class FeedbackCreateSchema(_InputSchema):
    """Fields for a new feedback item."""

    user_id: int
    text: str


class UserCreateSchema(_InputSchema):
    """Fields for a new user."""

    username: str
    password_hash: str
    role: str = "user"


class UserUpdateSchema(_InputSchema):
    """Updatable user fields; ``None`` leaves a field unchanged."""

    username: str | None = None
    password_hash: str | None = None
    role: str | None = None


class AuthTokenCreateSchema(_InputSchema):
    """Fields for a new auth token."""

    user_id: int
    token_hash: str
    expires_at: datetime
