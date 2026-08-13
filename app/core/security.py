"""
Cross-cutting security concerns: CORS, request-ID middleware, and an
authentication-ready dependency stub.

IMPORTANT: The company has not provided an authentication spec yet, so
`get_current_user` below is a clean placeholder. It currently allows all
requests through anonymously. Wire real auth (JWT / session / API key)
into this ONE function later and every route that depends on it will be
protected automatically.

Assumption — needs confirmation from company: authentication mechanism
(JWT vs session vs API gateway) is not yet defined.
"""

import uuid
from typing import Optional

from fastapi import Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from app.core.config import get_settings
from app.core.logging import request_id_ctx_var


def configure_cors(app) -> None:
    settings = get_settings()
    origins = settings.cors_origins_list

    if origins == ["*"] and settings.is_production:
        # Wildcard CORS in production means ANY website can call this API
        # from a user's browser using their cookies/session. That's fine
        # for a fully public, unauthenticated API, but dangerous once you
        # add auth. Set CORS_ORIGINS explicitly in production.
        pass

    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Attaches a unique request_id to every incoming request, exposes it
    on request.state, echoes it back as a response header, and makes it
    available to the logging formatter via a ContextVar."""

    def __init__(self, app: ASGIApp):
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id
        token = request_id_ctx_var.set(request_id)
        try:
            response = await call_next(request)
        finally:
            request_id_ctx_var.reset(token)
        response.headers["X-Request-ID"] = request_id
        return response


async def get_current_user(request: Request) -> Optional[dict]:
    """Placeholder auth dependency.

    Returns None for every request right now (anonymous access allowed).
    Once the company provides an auth mechanism, replace the body of this
    function with real token verification and it will apply everywhere
    it's used as a FastAPI dependency.
    """
    return None
