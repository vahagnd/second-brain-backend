import logging

from dependencies.auth import CredentialsDependency
from dependencies.repositories import (
    AuthTokenRepositoryDependency,
    FeedbackRepositoryDependency,
    UserRepositoryDependency,
)
from dependencies.user import CurrentUserDependency
from fastapi import APIRouter, HTTPException, status
from models.feedback import Feedback, FeedbackCreate
from models.user import UserChangePassword, UserDetail, UserUpdate
from second_brain_db.schemas import FeedbackCreateSchema, UserUpdateSchema
from second_brain_service.services.auth import AuthService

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
    return UserDetail(id=current_user.id, username=current_user.username, role=current_user.role)


@router.post("/feedback", status_code=status.HTTP_201_CREATED)
def create_feedback(
    create_body: FeedbackCreate,
    current_user: CurrentUserDependency,
    feedback_repo: FeedbackRepositoryDependency,
) -> Feedback:
    """Create feedback for the current authenticated user."""
    feedback = feedback_repo.add(FeedbackCreateSchema(user_id=current_user.id, text=create_body.text))
    logger.info("Feedback created: id=%s user_id=%s", feedback.id, current_user.id)
    return Feedback(
        id=feedback.id,
        text=feedback.text,
        created_at=feedback.created_at,
        updated_at=feedback.updated_at,
        user_id=feedback.user_id,
    )


@router.patch(
    "/me",
    status_code=status.HTTP_200_OK,
    responses={409: {"description": "Username already taken"}},
)
def update_me(
    update_body: UserUpdate,
    current_user: CurrentUserDependency,
    user_repo: UserRepositoryDependency,
) -> UserDetail:
    if update_body.new_username is not None:
        taken = user_repo.get_one_or_none_by_username(update_body.new_username)
        if taken is not None:
            logger.warning(
                "Update me failed: username already taken: %s user_id=%s",
                update_body.new_username,
                current_user.id,
            )
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already taken")

    updated = user_repo.update(current_user.id, UserUpdateSchema(username=update_body.new_username))
    logger.info("Updated me: user_id=%s username=%s", updated.id, updated.username)
    return UserDetail(id=updated.id, username=updated.username, role=updated.role)


@router.patch(
    "/me/password",
    status_code=status.HTTP_200_OK,
    responses={401: {"description": "Unauthenticated or invalid current password"}},
)
def change_my_password(
    update_body: UserChangePassword,
    current_user: CurrentUserDependency,
    credentials: CredentialsDependency,
    user_repo: UserRepositoryDependency,
    auth_token_repo: AuthTokenRepositoryDependency,
) -> UserDetail:
    """Update the current user's password and log out their other sessions."""
    if not AuthService.verify_password(update_body.current_password, current_user.password_hash):
        logger.warning("Change password failed: invalid current password: user_id=%s", current_user.id)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid current password")

    password_hash = AuthService.hash_password(update_body.new_password)
    updated = user_repo.update(current_user.id, UserUpdateSchema(password_hash=password_hash))
    auth_token_repo.delete_all_for_user(
        current_user.id,
        except_token_hash=AuthService.hash_token(credentials.credentials),
    )
    logger.info("Changed password: user_id=%s", updated.id)
    return UserDetail(id=updated.id, username=updated.username, role=updated.role)
