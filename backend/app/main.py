from __future__ import annotations

import json
import logging
import sys
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .api import auth, games, guest, misc, users
from .config import Settings
from .constants import PRIMARY_TAGLINE
from .db import Database
from .emailer import Mailer
from .errors import error_body, install_handlers
from .hints import HintProvider, make_provider
from .ratelimit import RateLimiter

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, str | None] = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "time": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
        }
        if record.exc_info and record.levelno >= logging.ERROR:
            payload["exc_type"] = record.exc_info[0].__name__ if record.exc_info[0] else None
        return json.dumps(payload)


def configure_logging(settings: Settings) -> None:
    root = logging.getLogger("impostor")
    if root.handlers:
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter() if settings.is_production else logging.Formatter("%(levelname)s %(name)s: %(message)s"))
    root.addHandler(handler)
    root.setLevel(logging.INFO)


def _origin_of(url: str) -> str | None:
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if not parts.scheme or not parts.netloc:
        return None
    return f"{parts.scheme}://{parts.netloc}"


def create_app(
    settings: Settings | None = None,
    hint_provider: HintProvider | None = None,
) -> FastAPI:
    settings = settings or Settings.from_env()
    settings.validate()
    configure_logging(settings)

    docs = None if settings.is_production else "/docs"
    app = FastAPI(
        title="Impostor Survival API",
        description=PRIMARY_TAGLINE,
        docs_url=docs,
        redoc_url=None,
        openapi_url=None if settings.is_production else "/openapi.json",
    )
    db = Database(settings.database_url)
    if settings.auto_create_tables:
        db.create_all()
    app.state.settings = settings
    app.state.db = db
    app.state.limiter = RateLimiter(db, settings.redis_url)
    app.state.mailer = Mailer(settings)
    app.state.hint_provider = hint_provider or make_provider(settings)

    allowed_origins = {o.rstrip("/") for o in settings.cors_origins}

    @app.middleware("http")
    async def origin_guard(request: Request, call_next):  # type: ignore[no-untyped-def]
        if request.method in UNSAFE_METHODS:
            origin = request.headers.get("origin")
            if origin is None and request.headers.get("referer"):
                origin = _origin_of(request.headers["referer"])
            if origin is not None and origin.rstrip("/") not in allowed_origins:
                return JSONResponse(error_body("bad_origin", "Request origin not allowed."), status_code=403)
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("Referrer-Policy", "same-origin")
        response.headers.setdefault("Cache-Control", "no-store")
        return response

    app.add_middleware(
        CORSMiddleware,
        allow_origins=sorted(allowed_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "Accept-Language"],
        expose_headers=["Retry-After"],
    )
    install_handlers(app)
    for router in (auth.router, guest.router, users.router, games.router, misc.router):
        app.include_router(router)
    return app


def get_app() -> FastAPI:
    return create_app()
