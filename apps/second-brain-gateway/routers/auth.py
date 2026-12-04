import logging

from dependencies.auth import CredentialsDependency
from dependencies.services import SessionServiceDependency, UserServiceDependency
from dependencies.user import CurrentUserDependency
from fastapi import APIRouter, status
from models.auth import LoginRequest, SignupRequest, TokenResponse
from models.user import UserDetail

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/signup",
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "Username already exists"}},
)
def signup(
    user_service: UserServiceDependency,
    signup_body: SignupRequest,
) -> UserDetail:
    """Create a regular user account."""
    user = user_service.create(signup_body.username, signup_body.password)
    logger.info("Signup successful: user_id=%s username=%s", user.id, user.username)
    return UserDetail.model_validate(user)


@router.post(
    "/login",
    status_code=status.HTTP_200_OK,
    responses={401: {"description": "Invalid credentials"}},
)
def login(
    session_service: SessionServiceDependency,
    login_body: LoginRequest,
) -> TokenResponse:
    """Authenticate a user and return a new auth token."""
    user, token = session_service.login(login_body.username, login_body.password)
    logger.info("Login successful: user_id=%s", user.id)
    return TokenResponse(access_token=token)


@router.post(
    "/logout",
    status_code=status.HTTP_200_OK,
    responses={401: {"description": "Unauthenticated"}},
)
def logout(
    current_user: CurrentUserDependency,
    credentials: CredentialsDependency,
    session_service: SessionServiceDependency,
) -> dict:
    """Delete the auth token used for this request."""
    session_service.logout(credentials.credentials)
    logger.info("Logout: user_id=%s", current_user.id)
    return {"message": "Logged out successfully"}
