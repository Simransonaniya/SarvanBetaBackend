"""
FastAPI application factory + entrypoint.

Wires together: logging, CORS, request-ID middleware, all routers,
startup (DB seed) and shutdown (DB close) events, and a global exception
handler so internal stack traces are never leaked to the frontend.
"""

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from app.api.routes import bookings, chat, conversations, feedback, health, providers, voice
#from app.api.routes import bookings, chat, conversations, feedback, health, providers
from app.core.config import get_settings
from app.core.logging import get_logger, setup_logging
from app.core.security import RequestIdMiddleware, configure_cors
from app.db.database import close_database_connection
from app.db.seed import seed_mock_providers, seed_mock_availability

setup_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    logger.info("Starting %s (%s environment)", settings.APP_NAME, settings.ENVIRONMENT)
    try:
        await seed_mock_providers()
        await seed_mock_availability()
    except Exception as exc:
        logger.warning("Database seeding against remote DB failed (%s). Falling back to in-memory store.", exc)
        from app.db import database
        database._mongo_failed = True
        await seed_mock_providers()
        await seed_mock_availability()
    yield
    await close_database_connection()
    logger.info("Shutdown complete")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=f"{settings.APP_NAME} AI Assistance Backend",
        description="Backend API for SarvanBeta's AI assistance module (Har Sawaal Ka Smart Saathi).",
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(RequestIdMiddleware)
    configure_cors(app)

    app.include_router(health.router)
    app.include_router(chat.router)
    app.include_router(conversations.router)
    app.include_router(providers.router)
    app.include_router(bookings.router)
    app.include_router(feedback.router)
    app.include_router(voice.router)

    @app.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        return JSONResponse(status_code=exc.status_code, content={"error": exc.detail})

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception):
        # Never leak internal stack traces to the frontend.
        logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
        return JSONResponse(
            status_code=500,
            content={"error": "Something went wrong on our end. Please try again."},
        )

    return app


app = create_app()