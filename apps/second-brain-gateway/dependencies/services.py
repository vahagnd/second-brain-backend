"""Service providers."""

from typing import Annotated

from fastapi.params import Depends
from second_brain_service.services.embedding import EmbeddingService
from second_brain_service.services.feedback import FeedbackService
from second_brain_service.services.note import NoteService
from second_brain_service.services.session import SessionService
from second_brain_service.services.user import UserService
from settings import auth_settings, similarity_search_settings

from dependencies.repositories import (
    AuthTokenRepositoryDependency,
    FeedbackRepositoryDependency,
    NoteRepositoryDependency,
    UserRepositoryDependency,
)


def get_embedding_service() -> EmbeddingService:
    """Get the embedding service; the model itself is loaded once per process."""
    return EmbeddingService()


EmbeddingServiceDependency = Annotated[
    EmbeddingService,
    Depends(get_embedding_service),
]


def get_user_service(
    user_repo: UserRepositoryDependency,
    auth_token_repo: AuthTokenRepositoryDependency,
) -> UserService:
    """Get the user service for this request's session."""
    return UserService(user_repo, auth_token_repo)


UserServiceDependency = Annotated[
    UserService,
    Depends(get_user_service),
]


def get_session_service(
    user_repo: UserRepositoryDependency,
    auth_token_repo: AuthTokenRepositoryDependency,
) -> SessionService:
    """Get the session service for this request's session."""
    return SessionService(user_repo, auth_token_repo, auth_settings.token_expire_days)


SessionServiceDependency = Annotated[
    SessionService,
    Depends(get_session_service),
]


def get_note_service(
    note_repo: NoteRepositoryDependency,
    embedding_service: EmbeddingServiceDependency,
) -> NoteService:
    """Get the note service for this request's session."""
    return NoteService(
        note_repo,
        embedding_service,
        duplicate_threshold=similarity_search_settings.threshold,
        duplicate_top_k=similarity_search_settings.top_k,
    )


NoteServiceDependency = Annotated[
    NoteService,
    Depends(get_note_service),
]


def get_feedback_service(feedback_repo: FeedbackRepositoryDependency) -> FeedbackService:
    """Get the feedback service for this request's session."""
    return FeedbackService(feedback_repo)


FeedbackServiceDependency = Annotated[
    FeedbackService,
    Depends(get_feedback_service),
]
