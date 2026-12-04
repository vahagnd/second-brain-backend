"""User service: accounts, passwords and roles."""

import logging

from second_brain_db.db.models import User
from second_brain_db.repository.auth_token import AuthTokenRepository
from second_brain_db.repository.user import UserRepository
from second_brain_db.schemas import UserCreateSchema, UserUpdateSchema

from second_brain_service.exceptions import ConflictError, InvalidCredentialsError, NotFoundError
from second_brain_service.services.auth import AuthService

logger = logging.getLogger(__name__)

ADMIN_ROLE = "admin"
USER_ROLE = "user"


class UserService:
    """User accounts. Password and role changes revoke the affected sessions."""

    def __init__(self, user_repo: UserRepository, auth_token_repo: AuthTokenRepository) -> None:
        """Initialize the service with its repositories."""
        self.user_repo = user_repo
        self.auth_token_repo = auth_token_repo

    def _store_password(self, user_id: int, new_password: str) -> User | None:
        """Hash and store a new password for a user."""
        return self.user_repo.update(user_id, UserUpdateSchema(password_hash=AuthService.hash_password(new_password)))

    def create(self, username: str, password: str, role: str = USER_ROLE) -> User:
        """
        Create a user with a hashed password.

        Parameters
        ----------
        username : str
            Unique username.
        password : str
            Plain password.
        role : str, optional
            Role of the new user, by default ``"user"``.

        Returns
        -------
        User
            The created user.

        Raises
        ------
        ConflictError
            If the username already exists.
        """
        if self.user_repo.get_one_or_none_by_username(username):
            logger.warning("Create user failed: username already exists: %s", username)
            msg = "Username already exists"
            raise ConflictError(msg)
        password_hash = AuthService.hash_password(password)
        return self.user_repo.add(UserCreateSchema(username=username, password_hash=password_hash, role=role))

    def has_admin(self) -> bool:
        """
        Tell whether at least one admin exists.

        Returns
        -------
        bool
            True if any user has the admin role.
        """
        return self.user_repo.count_by_role(ADMIN_ROLE) > 0

    def get_all(self) -> list[User]:
        """
        List all users, newest first.

        Returns
        -------
        list[User]
            Every user.
        """
        return self.user_repo.get_all()

    def get(self, user_id: int) -> User:
        """
        Get a user by ID.

        Parameters
        ----------
        user_id : int
            ID of the user.

        Returns
        -------
        User
            The user.

        Raises
        ------
        NotFoundError
            If the user does not exist.
        """
        user = self.user_repo.get_one_or_none(user_id)
        if not user:
            logger.warning("Get user failed: not found: id=%s", user_id)
            msg = "User not found"
            raise NotFoundError(msg)
        return user

    def delete(self, user_id: int) -> None:
        """
        Delete a user; their notes, feedback and sessions cascade.

        Parameters
        ----------
        user_id : int
            ID of the user.

        Raises
        ------
        NotFoundError
            If the user does not exist.
        """
        if not self.user_repo.delete(user_id):
            logger.warning("Delete user failed: not found: id=%s", user_id)
            msg = "User not found"
            raise NotFoundError(msg)

    def rename(self, user_id: int, new_username: str | None) -> User:
        """
        Change a user's username; ``None`` leaves it unchanged.

        Parameters
        ----------
        user_id : int
            ID of the user.
        new_username : str | None
            New unique username, or None for no change.

        Returns
        -------
        User
            The updated user.

        Raises
        ------
        NotFoundError
            If the user does not exist.
        ConflictError
            If the new username is already taken.
        """
        self.get(user_id)
        if new_username is not None and self.user_repo.get_one_or_none_by_username(new_username):
            logger.warning("Rename user failed: username already taken: %s user_id=%s", new_username, user_id)
            msg = "Username already taken"
            raise ConflictError(msg)
        return self.user_repo.update(user_id, UserUpdateSchema(username=new_username))

    def change_own_password(self, user: User, current_password: str, new_password: str, current_token: str) -> User:
        """
        Change a user's own password and end their other sessions.

        Parameters
        ----------
        user : User
            The authenticated user.
        current_password : str
            Their current plain password.
        new_password : str
            The new plain password.
        current_token : str
            The bearer token of this request; its session is kept.

        Returns
        -------
        User
            The updated user.

        Raises
        ------
        InvalidCredentialsError
            If ``current_password`` is wrong.
        """
        if not AuthService.verify_password(current_password, user.password_hash):
            logger.warning("Change password failed: invalid current password: user_id=%s", user.id)
            msg = "Invalid current password"
            raise InvalidCredentialsError(msg)
        updated = self._store_password(user.id, new_password)
        self.auth_token_repo.delete_all_for_user(user.id, except_token_hash=AuthService.hash_token(current_token))
        return updated

    def set_password(self, user_id: int, new_password: str) -> User:
        """
        Set a user's password and end all of their sessions.

        Parameters
        ----------
        user_id : int
            ID of the user.
        new_password : str
            The new plain password.

        Returns
        -------
        User
            The updated user.

        Raises
        ------
        NotFoundError
            If the user does not exist.
        """
        self.get(user_id)
        updated = self._store_password(user_id, new_password)
        self.auth_token_repo.delete_all_for_user(user_id)
        return updated

    def change_role(self, acting_user_id: int, user_id: int, role: str) -> User:
        """
        Change another user's role; on an actual change all of their sessions end.

        An admin cannot change their own role, so at least one admin always remains.

        Parameters
        ----------
        acting_user_id : int
            ID of the admin making the change.
        user_id : int
            ID of the user whose role changes.
        role : str
            The new role.

        Returns
        -------
        User
            The user, updated or unchanged.

        Raises
        ------
        ConflictError
            If ``user_id`` is the acting admin.
        NotFoundError
            If the user does not exist.
        """
        if user_id == acting_user_id:
            logger.warning("Update role failed: own role: id=%s", user_id)
            msg = "Cannot change your own role"
            raise ConflictError(msg)
        user = self.get(user_id)
        if user.role == role:
            return user
        updated = self.user_repo.update(user_id, UserUpdateSchema(role=role))
        self.auth_token_repo.delete_all_for_user(user_id)
        return updated
