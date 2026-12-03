from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from ..config import Settings
from ..db import Database
from ..deps import Owner, get_database, get_hint_provider, get_limiter, get_session, get_settings, require_owner
from ..hints import HintProvider
from ..ratelimit import RateLimiter
from ..services import games as svc
from .schemas import LetterIn, ScanIn, WordIn

router = APIRouter(prefix="/games", tags=["games"])


def _limit(owner: Owner, settings: Settings, limiter: RateLimiter) -> None:
    per_min = settings.game_actions_per_minute if owner.is_user else settings.guest_game_actions_per_minute
    limiter.hit(f"game:{owner.rate_key}", per_min, 60)


@router.post("", status_code=201)
def create_game(
    response: Response,
    owner: Owner = Depends(require_owner),
    db: Database = Depends(get_database),
    settings: Settings = Depends(get_settings),
    limiter: RateLimiter = Depends(get_limiter),
) -> dict:
    _limit(owner, settings, limiter)
    svc.expire_overdue(db, settings, owner)
    game, created = svc.start_game(db, settings, owner)
    if not created:
        response.status_code = 200
    return {"game": game, "created": created}


@router.get("")
def list_games(
    status: str | None = Query(default=None),
    sort: str = Query(default="date", pattern="^(date|score)$"),
    page: int = Query(default=1, ge=1, le=10_000),
    page_size: int = Query(default=20, ge=1, le=50),
    owner: Owner = Depends(require_owner),
    s: Session = Depends(get_session),
    db: Database = Depends(get_database),
    settings: Settings = Depends(get_settings),
) -> dict:
    s.rollback()
    svc.expire_overdue(db, settings, owner)
    return svc.list_games(s, owner, status, sort, page, page_size)


@router.get("/latest")
def latest(
    owner: Owner = Depends(require_owner),
    s: Session = Depends(get_session),
    db: Database = Depends(get_database),
    settings: Settings = Depends(get_settings),
) -> dict:
    s.rollback()
    svc.expire_overdue(db, settings, owner)
    game = svc.latest_game(s, owner)
    return {"game": svc.serialize_game(game, include_moves=True) if game else None}


@router.get("/{game_id}")
def get_game(
    game_id: str,
    owner: Owner = Depends(require_owner),
    s: Session = Depends(get_session),
    db: Database = Depends(get_database),
    settings: Settings = Depends(get_settings),
) -> dict:
    s.rollback()
    game = svc.get_owned(s, owner, game_id)
    if game.status == "in_progress" and svc.seconds_left(game) is not None and (svc.seconds_left(game) or 0) <= 0:
        s.rollback()
        return {"game": svc.play(db, settings, owner, game_id, "timeout", None, None)["game"]}
    return {"game": svc.serialize_game(game, include_moves=True)}


def _move(
    action: str,
    value: str | None,
    game_id: str,
    owner: Owner,
    db: Database,
    settings: Settings,
    limiter: RateLimiter,
    hint_provider: HintProvider | None,
) -> dict:
    _limit(owner, settings, limiter)
    return svc.play(db, settings, owner, game_id, action, value, hint_provider)


@router.post("/{game_id}/guess-letter")
def guess_letter(
    game_id: str,
    body: LetterIn,
    owner: Owner = Depends(require_owner),
    db: Database = Depends(get_database),
    settings: Settings = Depends(get_settings),
    limiter: RateLimiter = Depends(get_limiter),
) -> dict:
    return _move("letter", body.letter, game_id, owner, db, settings, limiter, None)


@router.post("/{game_id}/guess-word")
def guess_word(
    game_id: str,
    body: WordIn,
    owner: Owner = Depends(require_owner),
    db: Database = Depends(get_database),
    settings: Settings = Depends(get_settings),
    limiter: RateLimiter = Depends(get_limiter),
) -> dict:
    return _move("word", body.word, game_id, owner, db, settings, limiter, None)


@router.post("/{game_id}/scan")
def scan(
    game_id: str,
    body: ScanIn,
    owner: Owner = Depends(require_owner),
    db: Database = Depends(get_database),
    settings: Settings = Depends(get_settings),
    limiter: RateLimiter = Depends(get_limiter),
) -> dict:
    return _move("scan", body.letter, game_id, owner, db, settings, limiter, None)


@router.post("/{game_id}/hint")
def hint(
    game_id: str,
    owner: Owner = Depends(require_owner),
    db: Database = Depends(get_database),
    settings: Settings = Depends(get_settings),
    limiter: RateLimiter = Depends(get_limiter),
    provider: HintProvider = Depends(get_hint_provider),
) -> dict:
    result = _move("hint", None, game_id, owner, db, settings, limiter, provider)
    problem = getattr(provider, "last_error", None)
    if problem in ("key_rejected", "key_no_credit"):
        result["ai_warning"] = problem
    return result


@router.post("/{game_id}/abandon")
def abandon(
    game_id: str,
    owner: Owner = Depends(require_owner),
    db: Database = Depends(get_database),
    settings: Settings = Depends(get_settings),
    limiter: RateLimiter = Depends(get_limiter),
) -> dict:
    return _move("abandon", None, game_id, owner, db, settings, limiter, None)
