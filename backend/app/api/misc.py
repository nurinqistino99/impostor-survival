from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from ..constants import CATEGORIES_NOTE, CHARACTERS, MALAY_TAGLINE, PRIMARY_TAGLINE, SECONDARY_TAGLINE
from ..db import Database
from ..config import Settings
from ..deps import Owner, get_database, get_session, get_settings, optional_user
from ..engine.words import CATEGORIES
from ..services.leaderboard import leaderboard

router = APIRouter(tags=["misc"])


@router.get("/health")
def health(db: Database = Depends(get_database)) -> JSONResponse:
    try:
        db.ping()
    except Exception:
        return JSONResponse({"status": "error", "database": "unreachable"}, status_code=503)
    return JSONResponse({"status": "ok", "database": "ok"})


@router.get("/leaderboard")
def get_leaderboard(
    page: int = Query(default=1, ge=1, le=10_000),
    page_size: int = Query(default=20, ge=1, le=50),
    q: str | None = Query(default=None, max_length=32),
    viewer: Owner | None = Depends(optional_user),
    s: Session = Depends(get_session),
) -> dict:
    return leaderboard(
        s, page=page, page_size=page_size, q=q, viewer_user_id=viewer.id if viewer else None
    )


@router.get("/meta")
def meta(settings: Settings = Depends(get_settings)) -> dict:
    return {
        "desktop": settings.is_desktop,
        "reset_enabled": settings.reset_enabled,
        "taglines": {"primary": PRIMARY_TAGLINE, "secondary": SECONDARY_TAGLINE, "ms": MALAY_TAGLINE},
        "characters": list(CHARACTERS),
        "categories": list(CATEGORIES),
        "word_language_note": CATEGORIES_NOTE,
    }
