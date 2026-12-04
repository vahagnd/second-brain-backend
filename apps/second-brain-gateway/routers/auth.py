import logging
from datetime import UTC, datetime, timedelta

from dependencies.auth import CredentialsDependency
from dependencies.repositories import AuthTokenRepositoryDependency, UserRepositoryDependency
from dependencies.user import CurrentUserDependency
from fastapi import APIRouter, HTTPException, status
from models.auth import LoginRequest, SignupRequest, TokenResponse
from models.user import UserDetail
from second_brain_db.schemas import AuthTokenCreateSchema, UserCreateSchema
from second_brain_service.services.auth import AuthService
from settings import auth_settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/signup",
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "Username already exists"}},
)
def signup(
    signup_body: SignupRequest,
    user_repo: UserRepositoryDependency,
) -> UserDetail:
    """Create a regular user account."""
    if user_repo.get_one_or_none_by_username(signup_body.username):
        logger.warning("Signup failed: username already exists: %s", signup_body.username)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already exists")

    password_hash = AuthService.hash_password(signup_body.password)
    user = user_repo.add(UserCreateSchema(username=signup_body.username, password_hash=password_hash))
    logger.info("Signup successful: user_id=%s username=%s", user.id, user.username)
    return UserDetail(id=user.id, username=user.username, role=user.role)


@router.post(
    "/login",
    status_code=status.HTTP_200_OK,
    responses={401: {"description": "Invalid credentials"}},
)
def login(
    login_body: LoginRequest,
    user_repo: UserRepositoryDependency,
    auth_token_repo: AuthTokenRepositoryDependency,
) -> TokenResponse:
    """Authenticate a user and return a new auth token."""
    invalid = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid credentials",
    )
    user = user_repo.get_one_or_none_by_username(login_body.username)
    if not user:
        logger.warning("Login failed: unknown username=%s", login_body.username)
        raise invalid
    if not AuthService.verify_password(login_body.password, user.password_hash):
        logger.warning("Login failed: wrong password for user_id=%s", user.id)
        raise invalid

    auth_token_repo.delete_expired()
    token = AuthService.generate_token()
    auth_token_repo.add(
        AuthTokenCreateSchema(
            user_id=user.id,
            token_hash=AuthService.hash_token(token),
            expires_at=datetime.now(tz=UTC) + timedelta(days=auth_settings.token_expire_days),
        ),
    )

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
    auth_token_repo: AuthTokenRepositoryDependency,
) -> dict:
    """Delete the auth token used for this request."""
    auth_token_repo.delete_by_token_hash(AuthService.hash_token(credentials.credentials))
    logger.info("Logout: user_id=%s", current_user.id)
    return {"message": "Logged out successfully"}
