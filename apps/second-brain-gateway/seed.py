"""One-shot seed script run before the gateway starts."""

import logging
import sys
import time

from second_brain_service.services.embedding import get_embedding_model
from second_brain_service.settings import embedding_settings

logger = logging.getLogger(__name__)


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
        download_embedding_model()
    except Exception:
        logger.exception("Seed failed")
        sys.exit(1)
    logger.info("Seed completed")


if __name__ == "__main__":
    main()
