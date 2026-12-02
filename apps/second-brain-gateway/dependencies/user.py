from datetime import UTC, datetime
from typing import Annotated

from fastapi import HTTPException, status
from fastapi.params import Depends
from second_brain_db.db.models import User
from second_brain_service.services import AuthService

from dependencies.auth import CredentialsDependency
from dependencies.repositories import AuthTokenRepositoryDependency, UserRepositoryDependency


async def get_current_user(
    credentials: CredentialsDependency,
    user_repo: UserRepositoryDependency,
    auth_token_repo: AuthTokenRepositoryDependency,
) -> User:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Unauthenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )

    token_hash = AuthService.hash_token(credentials.credentials)
    auth_token = auth_token_repo.get_one_or_none_by_token_hash(token_hash)
    if auth_token is None:
        raise unauthorized

    if auth_token.expires_at < datetime.now(tz=UTC):
        auth_token_repo.delete_by_token_hash(token_hash)
        raise unauthorized

    user = user_repo.get_one_or_none(auth_token.user_id)
    if user is None:
        raise unauthorized

    return user


CurrentUserDependency = Annotated[
    User,
    Depends(get_current_user),
]


async def get_current_admin_user(
    current_user: CurrentUserDependency,
) -> User:
    if current_user.role != "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    return current_user


AdminUserDependency = Annotated[
    User,
    Depends(get_current_admin_user),
]
