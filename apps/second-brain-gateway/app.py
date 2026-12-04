import asyncio
import logging
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from routers import init_routers
from second_brain_service.services.embedding import get_embedding_model
from settings import app_settings
from utils.exception_handlers import init_exception_handlers

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logging.getLogger("uvicorn").handlers = []
logging.getLogger("uvicorn").propagate = True
logging.getLogger("uvicorn").setLevel(logging.WARNING)
logging.getLogger("uvicorn.access").handlers = []
logging.getLogger("uvicorn.access").propagate = True
logging.getLogger("uvicorn.error").handlers = []
logging.getLogger("uvicorn.error").propagate = True

logger = logging.getLogger("middleware")
startup_logger = logging.getLogger("startup")


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """
    Load the embedding model before the app starts serving requests.

    Parameters
    ----------
    _app : FastAPI
        The application instance (unused).

    Yields
    ------
    None
        Control back to FastAPI while the app is running.
    """
    start = time.time()
    startup_logger.info("Embedding model loading")
    await asyncio.to_thread(get_embedding_model)
    startup_logger.info("Embedding model loaded: %.1fs", time.time() - start)
    yield


app = FastAPI(root_path=app_settings.api_prefix, lifespan=lifespan)


@app.middleware("http")
async def log_requests(request: Request, call_next):  # noqa: ANN001, ANN201
    """Middleware to log incoming requests and their processing time."""
    start = time.time()
    response = await call_next(request)
    logger.info("%s %s %s %.3fs", request.method, request.url.path, response.status_code, time.time() - start)
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=app_settings.allow_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)


init_exception_handlers(app)
init_routers(app=app)
