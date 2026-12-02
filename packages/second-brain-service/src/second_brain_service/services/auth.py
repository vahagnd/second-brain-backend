"""Auth service for password hashing and opaque auth token handling."""

import hashlib
import secrets

from passlib.context import CryptContext

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    @staticmethod
    def hash_password(plain_password: str) -> str:
        """Hash a plain password with bcrypt."""
        return _pwd_context.hash(plain_password)

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Check a plain password against its bcrypt hash."""
        return _pwd_context.verify(plain_password, hashed_password)

    @staticmethod
    def generate_token() -> str:
        """Generate a cryptographically secure opaque auth token."""
        return secrets.token_urlsafe(32)

    @staticmethod
    def hash_token(token: str) -> str:
        """Return the SHA-256 hex digest of a token, the only form stored in the database."""
        return hashlib.sha256(token.encode()).hexdigest()
