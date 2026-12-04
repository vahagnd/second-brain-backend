"""One-shot seed script run before the gateway starts."""

import logging
import sys
import time

from second_brain_db.db.engine import session_maker
from second_brain_db.repository.auth_token import AuthTokenRepository
from second_brain_db.repository.user import UserRepository
from second_brain_service.exceptions import ConflictError
from second_brain_service.services.embedding import get_embedding_model
from second_brain_service.services.user import ADMIN_ROLE, UserService
from second_brain_service.settings import embedding_settings
from settings import admin_bootstrap_settings

logger = logging.getLogger(__name__)


class SeedError(Exception):
    """Raised when a seed step cannot complete."""


def ensure_initial_admin() -> None:
    """
    Create the initial admin from ``ADMIN_USERNAME`` / ``ADMIN_PASSWORD`` if no admin exists yet.

    Does nothing when any user with the admin role already exists, so it is safe to run on every start.

    Raises
    ------
    SeedError
        If no admin exists and the credentials are missing or empty, or the username is taken by a non-admin.
    """
    with session_maker() as session:
        user_service = UserService(UserRepository(session), AuthTokenRepository(session))
        if user_service.has_admin():
            logger.info("Initial admin skipped: an admin already exists")
            return

        username = admin_bootstrap_settings.username
        password = admin_bootstrap_settings.password.get_secret_value() if admin_bootstrap_settings.password else ""
        if not username or not password:
            msg = "No admin exists and ADMIN_USERNAME / ADMIN_PASSWORD are not set"
            raise SeedError(msg)
        try:
            user = user_service.create(username, password, ADMIN_ROLE)
        except ConflictError as exc:
            msg = f"No admin exists and username {username!r} is taken by a non-admin user"
            raise SeedError(msg) from exc
        logger.info("Initial admin created: id=%s username=%s", user.id, user.username)


def download_embedding_model() -> None:
    """Download the embedding model into the Hugging Face cache (``HF_HOME``)."""
    start = time.time()
    logger.info("Embedding model download started: model=%s", embedding_settings.model)
    get_embedding_model()
    logger.info("Embedding model ready: model=%s, %.1fs", embedding_settings.model, time.time() - start)


def main() -> None:
    """Run all seed steps in order; exit with a non-zero code on failure."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    try:
        ensure_initial_admin()
        download_embedding_model()
    except Exception:
        logger.exception("Seed failed")
        sys.exit(1)
    logger.info("Seed completed")


if __name__ == "__main__":
    main()
