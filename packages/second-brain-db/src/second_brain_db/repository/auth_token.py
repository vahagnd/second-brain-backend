"""Auth token repository."""

from sqlalchemy import delete, func

from second_brain_db.db.models import AuthToken
from second_brain_db.repository.base import BaseRepository
from second_brain_db.schemas import AuthTokenCreateSchema, EmptyUpdateSchema


class AuthTokenRepository(BaseRepository[AuthToken, AuthTokenCreateSchema, EmptyUpdateSchema]):
    """Data access for ``AuthToken`` rows."""

    model = AuthToken

    def get_one_or_none_by_token_hash(self, token_hash: str) -> AuthToken | None:
        """Get an auth token by its hash, or return None if it doesn't exist."""
        result = self.session.execute(self._select(token_hash=token_hash))
        return result.scalars().first()

    def delete_by_token_hash(self, token_hash: str) -> bool:
        """Delete an auth token by its hash. Returns True if a token was deleted."""
        stmt = delete(AuthToken).where(AuthToken.token_hash == token_hash)
        result = self.session.execute(stmt)
        self.session.commit()
        return result.rowcount > 0

    def delete_all_for_user(self, user_id: int, except_token_hash: str | None = None) -> int:
        """Delete all auth tokens of a user, optionally keeping one. Returns the number of deleted tokens."""
        stmt = delete(AuthToken).where(AuthToken.user_id == user_id)
        if except_token_hash is not None:
            stmt = stmt.where(AuthToken.token_hash != except_token_hash)
        result = self.session.execute(stmt)
        self.session.commit()
        return result.rowcount

    def delete_expired(self) -> int:
        """Delete all expired auth tokens. Returns the number of deleted tokens."""
        stmt = delete(AuthToken).where(AuthToken.expires_at < func.now())
        result = self.session.execute(stmt)
        self.session.commit()
        return result.rowcount
