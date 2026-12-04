import logging

from dependencies.services import FeedbackServiceDependency, UserServiceDependency
from dependencies.user import AdminUserDependency
from fastapi import APIRouter, status
from models.feedback import Feedback, FeedbackListResponse
from models.user import UserCreate, UserDetail, UserListResponse, UserUpdate, UserUpdatePassword, UserUpdateRole

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/admin",
    tags=["admin"],
    responses={
        401: {"description": "Unauthenticated"},
        403: {"description": "Forbidden - admin role required"},
    },
)


@router.post(
    "/users",
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "Username already exists"}},
)
def create_user(
    admin_user: AdminUserDependency,
    user_service: UserServiceDependency,
    create_body: UserCreate,
) -> UserDetail:
    """Create a new user in db."""
    user = user_service.create(create_body.username, create_body.password, create_body.role)
    logger.info("User created: id=%s username=%s role=%s", user.id, user.username, user.role)
    return UserDetail.model_validate(user)


@router.get("/feedback", status_code=status.HTTP_200_OK)
def list_feedbacks(
    admin_user: AdminUserDependency,
    feedback_service: FeedbackServiceDependency,
) -> FeedbackListResponse:
    """List all feedback."""
    feedback_items = [Feedback.model_validate(feedback) for feedback in feedback_service.get_all()]
    logger.info("Listed feedback: total=%s", len(feedback_items))
    return FeedbackListResponse(total=len(feedback_items), items=feedback_items)


@router.delete(
    "/feedback/{feedback_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"description": "Feedback not found"}},
)
def delete_feedback(
    admin_user: AdminUserDependency,
    feedback_service: FeedbackServiceDependency,
    feedback_id: int,
) -> None:
    """Delete feedback by ID."""
    feedback_service.delete(feedback_id)
    logger.info("Feedback deleted: id=%s", feedback_id)


@router.get("/users", status_code=status.HTTP_200_OK)
def list_users(
    admin_user: AdminUserDependency,
    user_service: UserServiceDependency,
) -> UserListResponse:
    """List all users."""
    user_list = [UserDetail.model_validate(user) for user in user_service.get_all()]
    logger.info("Listed users: total=%s", len(user_list))
    return UserListResponse(total=len(user_list), items=user_list)


@router.get(
    "/users/{user_id}",
    status_code=status.HTTP_200_OK,
    responses={404: {"description": "User not found"}},
)
def get_user(
    admin_user: AdminUserDependency,
    user_service: UserServiceDependency,
    user_id: int,
) -> UserDetail:
    """Get a user by ID."""
    user = user_service.get(user_id)
    logger.info("Got user: id=%s", user_id)
    return UserDetail.model_validate(user)


@router.delete(
    "/users/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"description": "User not found"}},
)
def delete_user(
    admin_user: AdminUserDependency,
    user_service: UserServiceDependency,
    user_id: int,
) -> None:
    """Delete a user by ID."""
    user_service.delete(user_id)
    logger.info("User deleted: id=%s", user_id)


@router.patch(
    "/users/{user_id}",
    status_code=status.HTTP_200_OK,
    responses={
        404: {"description": "User not found"},
        409: {"description": "Username already taken"},
    },
)
def update_user(
    admin_user: AdminUserDependency,
    user_service: UserServiceDependency,
    user_id: int,
    update_body: UserUpdate,
) -> UserDetail:
    """Update a user's username."""
    updated = user_service.rename(user_id, update_body.new_username)
    logger.info("User updated: id=%s username=%s", updated.id, updated.username)
    return UserDetail.model_validate(updated)


@router.patch(
    "/users/{user_id}/password",
    status_code=status.HTTP_200_OK,
    responses={404: {"description": "User not found"}},
)
def update_user_password(
    admin_user: AdminUserDependency,
    user_service: UserServiceDependency,
    user_id: int,
    update_body: UserUpdatePassword,
) -> UserDetail:
    """Update a user's password and log out all of their sessions."""
    updated = user_service.set_password(user_id, update_body.new_password)
    logger.info("Password updated: id=%s", updated.id)
    return UserDetail.model_validate(updated)


@router.patch(
    "/users/{user_id}/role",
    status_code=status.HTTP_200_OK,
    responses={
        404: {"description": "User not found"},
        409: {"description": "Cannot change your own role"},
    },
)
def update_user_role(
    admin_user: AdminUserDependency,
    user_service: UserServiceDependency,
    user_id: int,
    update_body: UserUpdateRole,
) -> UserDetail:
    """Change a user's role and log out all of their sessions.

    An admin cannot change their own role, so at least one admin always remains.
    """
    updated = user_service.change_role(admin_user.id, user_id, update_body.role)
    logger.info("Role set: id=%s role=%s by admin_id=%s", updated.id, updated.role, admin_user.id)
    return UserDetail.model_validate(updated)
