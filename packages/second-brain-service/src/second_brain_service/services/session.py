"""Session service: login, logout and auth token checks."""

import logging
from datetime import UTC, datetime, timedelta

from second_brain_db.db.models import User
from second_brain_db.repository.auth_token import AuthTokenRepository
from second_brain_db.repository.user import UserRepository
from second_brain_db.schemas import AuthTokenCreateSchema

from second_brain_service.exceptions import InvalidCredentialsError, UnauthenticatedError
from second_brain_service.services.auth import AuthService

logger = logging.getLogger(__name__)


class SessionService:
    """Opaque bearer-token sessions stored as SHA-256 hashes."""

    def __init__(
        self,
        user_repo: UserRepository,
        auth_token_repo: AuthTokenRepository,
        token_expire_days: int,
    ) -> None:
        """Initialize the service with its repositories and the token lifetime in days."""
        self.user_repo = user_repo
        self.auth_token_repo = auth_token_repo
        self.token_expire_days = token_expire_days

    def login(self, username: str, password: str) -> tuple[User, str]:
        """
        Check credentials and start a new session.

        Expired tokens of all users are deleted as a side effect.

        Parameters
        ----------
        username : str
            Username.
        password : str
            Plain password.

        Returns
        -------
        tuple[User, str]
            The user and the new plain token; only its hash is stored.

        Raises
        ------
        InvalidCredentialsError
            If the username is unknown or the password is wrong.
        """
        user = self.user_repo.get_one_or_none_by_username(username)
        if not user:
            logger.warning("Login failed: unknown username=%s", username)
            msg = "Invalid credentials"
            raise InvalidCredentialsError(msg)
        if not AuthService.verify_password(password, user.password_hash):
            logger.warning("Login failed: wrong password for user_id=%s", user.id)
            msg = "Invalid credentials"
            raise InvalidCredentialsError(msg)

        self.auth_token_repo.delete_expired()
        token = AuthService.generate_token()
        self.auth_token_repo.add(
            AuthTokenCreateSchema(
                user_id=user.id,
                token_hash=AuthService.hash_token(token),
                expires_at=datetime.now(tz=UTC) + timedelta(days=self.token_expire_days),
            ),
        )
        return user, token

    def logout(self, token: str) -> None:
        """
        End the session of a token.

        Parameters
        ----------
        token : str
            Plain bearer token.
        """
        self.auth_token_repo.delete_by_token_hash(AuthService.hash_token(token))

    def authenticate(self, token: str) -> User:
        """
        Resolve a bearer token to its user; an expired token is deleted.

        Parameters
        ----------
        token : str
            Plain bearer token.

        Returns
        -------
        User
            The token's owner.

        Raises
        ------
        UnauthenticatedError
            If the token is unknown or expired, or its user no longer exists.
        """
        msg = "Unauthenticated"
        token_hash = AuthService.hash_token(token)
        auth_token = self.auth_token_repo.get_one_or_none_by_token_hash(token_hash)
        if auth_token is None:
            raise UnauthenticatedError(msg)
        if auth_token.expires_at < datetime.now(tz=UTC):
            self.auth_token_repo.delete_by_token_hash(token_hash)
            raise UnauthenticatedError(msg)
        user = self.user_repo.get_one_or_none(auth_token.user_id)
        if user is None:
            raise UnauthenticatedError(msg)
        return user
