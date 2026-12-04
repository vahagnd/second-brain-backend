"""User repository."""

from sqlalchemy import func, select

from second_brain_db.db.models import User
from second_brain_db.repository.base import BaseRepository
from second_brain_db.schemas import UserCreateSchema, UserUpdateSchema


class UserRepository(BaseRepository[User, UserCreateSchema, UserUpdateSchema]):
    """Data access for ``User`` rows."""

    model = User

    def get_one_or_none_by_username(self, username: str) -> User | None:
        """Get a user by their username, or return None if they don't exist."""
        result = self.session.execute(self._select(username=username))
        return result.scalars().first()

    def count_by_role(self, role: str) -> int:
        """Count the users that have the given role."""
        stmt = select(func.count()).select_from(User).where(User.role == role)
        result = self.session.execute(stmt)
        return result.scalar_one()
