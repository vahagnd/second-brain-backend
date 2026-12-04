"""Feedback service."""

import logging

from second_brain_db.db.models import Feedback
from second_brain_db.repository.feedback import FeedbackRepository
from second_brain_db.schemas import FeedbackCreateSchema

from second_brain_service.exceptions import NotFoundError

logger = logging.getLogger(__name__)


class FeedbackService:
    """User feedback: submit, list and delete."""

    def __init__(self, feedback_repo: FeedbackRepository) -> None:
        """Initialize the service with its repository."""
        self.feedback_repo = feedback_repo

    def create(self, user_id: int, text: str) -> Feedback:
        """
        Store feedback from a user.

        Parameters
        ----------
        user_id : int
            Author of the feedback.
        text : str
            Feedback text.

        Returns
        -------
        Feedback
            The stored feedback.
        """
        return self.feedback_repo.add(FeedbackCreateSchema(user_id=user_id, text=text))

    def get_all(self) -> list[Feedback]:
        """
        List all feedback, newest first.

        Returns
        -------
        list[Feedback]
            Every feedback item.
        """
        return self.feedback_repo.get_all()

    def delete(self, feedback_id: int) -> None:
        """
        Delete a feedback item.

        Parameters
        ----------
        feedback_id : int
            ID of the feedback item.

        Raises
        ------
        NotFoundError
            If the feedback item does not exist.
        """
        if not self.feedback_repo.delete(feedback_id):
            logger.warning("Delete feedback failed: not found: id=%s", feedback_id)
            msg = "Feedback not found"
            raise NotFoundError(msg)
