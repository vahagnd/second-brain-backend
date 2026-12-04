from typing import Annotated

from fastapi import HTTPException, status
from fastapi.params import Depends
from second_brain_db.db.models import User
from second_brain_service.services.user import ADMIN_ROLE

from dependencies.auth import CredentialsDependency
from dependencies.services import SessionServiceDependency


async def get_current_user(
    credentials: CredentialsDependency,
    session_service: SessionServiceDependency,
) -> User:
    """Resolve the bearer token to its user; ``UnauthenticatedError`` becomes a 401."""
    return session_service.authenticate(credentials.credentials)


CurrentUserDependency = Annotated[
    User,
    Depends(get_current_user),
]


async def get_current_admin_user(
    current_user: CurrentUserDependency,
) -> User:
    """Require the current user to be an admin."""
    if current_user.role != ADMIN_ROLE:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Forbidden")
    return current_user


AdminUserDependency = Annotated[
    User,
    Depends(get_current_admin_user),
]
