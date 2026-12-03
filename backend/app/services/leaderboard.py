from __future__ import annotations

from typing import Any

from sqlalchemy import Float, cast, func, or_, select
from sqlalchemy.orm import Session

from ..engine.rules import FINISHED_STATUSES
from ..models import Game, PlayerProfile

NO_GAMES_AVG = 1_000_000.0


def _ranked():
    avg_wrong = (
        select(
            Game.user_id.label("uid"),
            func.avg(cast(Game.wrong_guesses, Float)).label("avg_wrong"),
        )
        .where(Game.user_id.is_not(None), Game.status.in_(FINISHED_STATUSES))
        .group_by(Game.user_id)
        .subquery()
    )
    avg_col = func.coalesce(avg_wrong.c.avg_wrong, NO_GAMES_AVG)
    rank = func.row_number().over(
        order_by=[
            PlayerProfile.total_score.desc(),
            PlayerProfile.total_wins.desc(),
            avg_col.asc(),
            PlayerProfile.player_id.asc(),
        ]
    )
    return (
        select(
            PlayerProfile.user_id.label("user_id"),
            PlayerProfile.player_id.label("player_id"),
            PlayerProfile.username.label("username"),
            PlayerProfile.selected_character.label("selected_character"),
            PlayerProfile.country_code.label("country_code"),
            PlayerProfile.total_wins.label("total_wins"),
            PlayerProfile.total_games.label("total_games"),
            PlayerProfile.total_score.label("total_score"),
            rank.label("rank"),
        )
        .select_from(PlayerProfile)
        .outerjoin(avg_wrong, avg_wrong.c.uid == PlayerProfile.user_id)
        .subquery()
    )


def win_rate(wins: int, games: int) -> float:
    return round(100.0 * wins / games, 1) if games else 0.0


def _row(r: Any, viewer_id: str | None) -> dict[str, Any]:
    return {
        "rank": int(r.rank),
        "username": r.username,
        "player_id": r.player_id,
        "selected_character": r.selected_character,
        "country_code": r.country_code,
        "total_wins": r.total_wins,
        "total_games": r.total_games,
        "win_rate": win_rate(r.total_wins, r.total_games),
        "total_score": r.total_score,
        "is_me": viewer_id is not None and r.user_id == viewer_id,
    }


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def leaderboard(
    s: Session,
    *,
    page: int,
    page_size: int,
    q: str | None,
    viewer_user_id: str | None,
) -> dict[str, Any]:
    ranked = _ranked()
    base = select(ranked)
    search = (q or "").strip()
    if search:
        base = base.where(
            or_(
                func.lower(ranked.c.username).like(f"%{_escape_like(search.lower())}%", escape="\\"),
                ranked.c.player_id == search.upper(),
            )
        )
    total = s.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = s.execute(
        base.order_by(ranked.c.rank).offset((page - 1) * page_size).limit(page_size)
    ).all()
    my_rank = None
    if viewer_user_id:
        mine = s.execute(select(ranked).where(ranked.c.user_id == viewer_user_id)).first()
        if mine is not None:
            my_rank = _row(mine, viewer_user_id)
    items = [_row(r, viewer_user_id) for r in rows]
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "podium": items[:3] if page == 1 and not search else [],
        "my_rank": my_rank,
    }


def rank_of(s: Session, user_id: str) -> int | None:
    ranked = _ranked()
    value = s.scalar(select(ranked.c.rank).where(ranked.c.user_id == user_id))
    return int(value) if value is not None else None
