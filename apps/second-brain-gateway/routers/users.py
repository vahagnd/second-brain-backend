import logging

from dependencies.auth import CredentialsDependency
from dependencies.services import FeedbackServiceDependency, UserServiceDependency
from dependencies.user import CurrentUserDependency
from fastapi import APIRouter, status
from models.feedback import Feedback, FeedbackCreate
from models.user import UserChangePassword, UserDetail, UserUpdate

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/users",
    tags=["users"],
    responses={401: {"description": "Unauthenticated"}},
)


@router.get("/me", status_code=status.HTTP_200_OK)
def get_current_user(current_user: CurrentUserDependency) -> UserDetail:
    """Get the current authenticated user's details."""
    logger.info("Get current user: user_id=%s", current_user.id)
    return UserDetail.model_validate(current_user)


@router.post("/feedback", status_code=status.HTTP_201_CREATED)
def create_feedback(
    current_user: CurrentUserDependency,
    feedback_service: FeedbackServiceDependency,
    create_body: FeedbackCreate,
) -> Feedback:
    """Create feedback for the current authenticated user."""
    feedback = feedback_service.create(current_user.id, create_body.text)
    logger.info("Feedback created: id=%s user_id=%s", feedback.id, current_user.id)
    return Feedback.model_validate(feedback)


@router.patch(
    "/me",
    status_code=status.HTTP_200_OK,
    responses={409: {"description": "Username already taken"}},
)
def update_me(
    current_user: CurrentUserDependency,
    user_service: UserServiceDependency,
    update_body: UserUpdate,
) -> UserDetail:
    """Update the current user's username."""
    updated = user_service.rename(current_user.id, update_body.new_username)
    logger.info("Updated me: user_id=%s username=%s", updated.id, updated.username)
    return UserDetail.model_validate(updated)


@router.patch(
    "/me/password",
    status_code=status.HTTP_200_OK,
    responses={401: {"description": "Unauthenticated or invalid current password"}},
)
def change_my_password(
    current_user: CurrentUserDependency,
    credentials: CredentialsDependency,
    user_service: UserServiceDependency,
    update_body: UserChangePassword,
) -> UserDetail:
    """Update the current user's password and log out their other sessions."""
    updated = user_service.change_own_password(
        current_user,
        update_body.current_password,
        update_body.new_password,
        current_token=credentials.credentials,
    )
    logger.info("Changed password: user_id=%s", updated.id)
    return UserDetail.model_validate(updated)
