from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..constants import PREFERENCE_DEFAULTS
from ..deps import Owner
from ..engine.rules import FINISHED_STATUSES, WON
from ..models import Achievement, Game, GuestSession, PlayerProfile, User, UserAchievement
from . import games as game_service
from .leaderboard import rank_of, win_rate


def _prefs(raw: dict[str, Any] | None) -> dict[str, Any]:
    merged = dict(PREFERENCE_DEFAULTS)
    merged.update(raw or {})
    return merged


def serialize_profile(user: User, profile: PlayerProfile) -> dict[str, Any]:
    return {
        "kind": "user",
        "email": user.email,
        "player_id": profile.player_id,
        "username": profile.username,
        "selected_character": profile.selected_character,
        "country_code": profile.country_code,
        "language": profile.language,
        "preferences": _prefs(profile.preferences),
        "total_games": profile.total_games,
        "total_wins": profile.total_wins,
        "total_losses": profile.total_losses,
        "total_score": profile.total_score,
        "win_rate": win_rate(profile.total_wins, profile.total_games),
        "created_at": profile.created_at.isoformat() + "Z",
    }


def serialize_guest(guest: GuestSession) -> dict[str, Any]:
    return {
        "kind": "guest",
        "display_name": guest.display_name,
        "selected_character": guest.selected_character,
        "country_code": guest.country_code,
        "language": guest.language,
        "preferences": _prefs(guest.preferences),
        "expires_at": guest.expires_at.isoformat() + "Z",
    }


def achievements_for(s: Session, user_id: str | None) -> list[dict[str, Any]]:
    unlocked: dict[int, Any] = {}
    if user_id:
        for ua in s.scalars(select(UserAchievement).where(UserAchievement.user_id == user_id)):
            unlocked[ua.achievement_id] = ua
    out = []
    for ach in s.scalars(select(Achievement).order_by(Achievement.id)):
        ua = unlocked.get(ach.id)
        out.append(
            {
                "code": ach.code,
                "name": ach.name,
                "description": ach.description,
                "unlocked": ua is not None,
                "awarded_at": ua.awarded_at.isoformat() + "Z" if ua else None,
            }
        )
    return out


def summary(s: Session, owner: Owner, guest_games_left: int | None = None) -> dict[str, Any]:
    recent = s.scalars(
        select(Game)
        .where(game_service.owner_clause(owner), Game.status.in_(FINISHED_STATUSES))
        .order_by(Game.completed_at.desc())
        .limit(5)
    ).all()
    active = game_service.active_game(s, owner)
    data: dict[str, Any] = {
        "recent_games": [game_service.serialize_summary(g) for g in recent],
        "active_game": game_service.serialize_summary(active) if active else None,
    }
    if owner.is_user and owner.profile is not None:
        p = owner.profile
        data["stats"] = {
            "total_games": p.total_games,
            "total_wins": p.total_wins,
            "total_losses": p.total_losses,
            "win_rate": win_rate(p.total_wins, p.total_games),
            "total_score": p.total_score,
            "current_streak": game_service.current_streak(s, owner.id),
            "rank": rank_of(s, owner.id),
        }
        data["achievements"] = achievements_for(s, owner.id)
        data["kind"] = "user"
        return data
    finished = select(Game).where(game_service.owner_clause(owner), Game.status.in_(FINISHED_STATUSES)).subquery()
    total = s.scalar(select(func.count()).select_from(finished)) or 0
    wins = s.scalar(select(func.count()).select_from(finished).where(finished.c.status == WON)) or 0
    streak = 0
    for g in s.scalars(
        select(Game.status)
        .where(game_service.owner_clause(owner), Game.status.in_(FINISHED_STATUSES))
        .order_by(Game.completed_at.desc())
    ):
        if g != WON:
            break
        streak += 1
    data["stats"] = {
        "total_games": total,
        "total_wins": wins,
        "total_losses": total - wins,
        "win_rate": win_rate(wins, total),
        "total_score": None,
        "current_streak": streak,
        "rank": None,
        "guest_games_left": guest_games_left,
    }
    data["achievements"] = []
    data["kind"] = "guest"
    return data