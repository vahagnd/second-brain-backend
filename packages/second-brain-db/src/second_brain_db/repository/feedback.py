"""Feedback repository."""

from second_brain_db.db.models import Feedback
from second_brain_db.repository.base import BaseRepository
from second_brain_db.schemas import EmptyUpdateSchema, FeedbackCreateSchema


class FeedbackRepository(BaseRepository[Feedback, FeedbackCreateSchema, EmptyUpdateSchema]):
    """Data access for ``Feedback`` rows."""

    model = Feedback
