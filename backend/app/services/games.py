from __future__ import annotations

import logging
import secrets
import time
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session
from sqlalchemy.orm.exc import StaleDataError

from .. import clock
from ..config import Settings
from ..db import Database
from ..deps import Owner
from ..engine import rules
from ..engine.rules import FINISHED_STATUSES, IN_PROGRESS, WON, EngineError, GameState, MoveOutcome
from ..engine.words import WORDS, get_entry
from ..errors import ApiError, not_found
from ..hints import HintProvider
from ..models import Achievement, Game, GameMove, GuestSession, PlayerProfile, UserAchievement
from ..security import new_rng_seed

log = logging.getLogger("impostor.games")

MOVE_RETRIES = 6
ACTIONS = ("letter", "word", "scan", "hint", "abandon", "timeout")


def seconds_left(game: Game) -> float | None:
    """Seconds until the airlock opens, from the server clock. None = no timer."""
    if game.deadline_at is None:
        return None
    return (game.deadline_at - clock.utcnow()).total_seconds()


# ---------- state mapping ----------

def owner_clause(owner: Owner) -> Any:
    if owner.kind == "user":
        return Game.user_id == owner.id
    return Game.guest_session_id == owner.id


def to_state(game: Game) -> GameState:
    entry = get_entry(game.secret_word)
    return GameState(
        secret_word=game.secret_word,
        category=game.category,
        fixed_hint=entry.hint if entry else f"It belongs to the category {game.category}.",
        lives=game.lives,
        max_lives=game.max_lives,
        guessed_letters=list(game.guessed_letters or ""),
        wrong_guesses=game.wrong_guesses,
        scan_used=game.scan_used,
        scan_letter=game.scan_letter,
        hint_used=game.hint_used,
        hint_text=game.hint_text,
        locked_letter=game.locked_letter,
        station_index=game.station_index,
        rng_seed=game.rng_seed,
        move_count=game.version,
        status=game.status,
        score=game.score,
    )


def apply_state(game: Game, state: GameState) -> None:
    game.lives = state.lives
    game.guessed_letters = "".join(state.guessed_letters)
    game.wrong_guesses = state.wrong_guesses
    game.scan_used = state.scan_used
    game.scan_letter = state.scan_letter
    game.hint_used = state.hint_used
    game.hint_text = state.hint_text
    game.locked_letter = state.locked_letter
    game.station_index = state.station_index
    game.status = state.status
    game.score = state.score


# ---------- serialization (the only place game data leaves the backend) ----------

def _iso(value: datetime | None) -> str | None:
    return value.isoformat() + "Z" if value else None


def serialize_move(move: GameMove) -> dict[str, Any]:
    return {
        "move_number": move.move_number,
        "action": move.action,
        "input": move.input,
        "result": move.result,
        "created_at": _iso(move.created_at),
    }


def serialize_game(game: Game, include_moves: bool = False) -> dict[str, Any]:
    state = to_state(game)
    finished = game.status in FINISHED_STATUSES
    hint_ok, hint_reason = rules.hint_status(state)
    scan_ok, scan_reason = rules.scan_status(state)
    data: dict[str, Any] = {
        "id": game.id,
        "status": game.status,
        "category": game.category,
        "word_length": len(game.secret_word),
        "pattern": rules.pattern(state),
        "guessed_letters": list(state.guessed_letters),
        "correct_letters": rules.correct_letters(state),
        "wrong_letters": rules.wrong_letters(state),
        "lives": game.lives,
        "max_lives": game.max_lives,
        "wrong_guesses": game.wrong_guesses,
        "scan_used": game.scan_used,
        "scan_letter": game.scan_letter,
        "scan_count": game.secret_word.count(game.scan_letter) if game.scan_letter else None,
        "scan_available": scan_ok,
        "scan_unavailable_reason": scan_reason,
        "hint_used": game.hint_used,
        "hint_text": game.hint_text,
        "hint_available": hint_ok,
        "hint_unavailable_reason": hint_reason,
        "hint_min_wrong_guesses": rules.HINT_MIN_WRONG_GUESSES,
        "locked_letter": game.locked_letter,
        "station_index": game.station_index,
        "station_name": rules.STATIONS[game.station_index],
        "selected_character": game.selected_character,
        "started_at": _iso(game.started_at),
        "completed_at": _iso(game.completed_at),
        "score": game.score if finished else None,
        "secret_word": game.secret_word if finished else None,
        "owner_type": "user" if game.user_id else "guest",
        "deadline_at": _iso(game.deadline_at),
        "time_limit_seconds": (
            int((game.deadline_at - game.started_at).total_seconds()) if game.deadline_at else None
        ),
        "seconds_left": (
            max(0, int(seconds_left(game) or 0)) if game.deadline_at and not finished else None
        ),
        "time_bonus_per_second": rules.TIME_BONUS_PER_SECOND,
    }
    if include_moves:
        data["moves"] = [serialize_move(m) for m in game.moves]
    if not finished:
        data["secret_word"] = None
    return data


def serialize_summary(game: Game) -> dict[str, Any]:
    finished = game.status in FINISHED_STATUSES
    return {
        "id": game.id,
        "status": game.status,
        "category": game.category,
        "word_length": len(game.secret_word),
        "lives": game.lives,
        "max_lives": game.max_lives,
        "wrong_guesses": game.wrong_guesses,
        "scan_used": game.scan_used,
        "hint_used": game.hint_used,
        "score": game.score if finished else None,
        "station_index": game.station_index,
        "selected_character": game.selected_character,
        "started_at": _iso(game.started_at),
        "completed_at": _iso(game.completed_at),
        "secret_word": game.secret_word if finished else None,
    }


# ---------- queries ----------

def get_owned(s: Session, owner: Owner, game_id: str, for_update: bool = False) -> Game:
    q = select(Game).where(Game.id == game_id, owner_clause(owner))
    if for_update:
        q = q.with_for_update()
    game = s.scalar(q)
    if game is None:
        raise not_found()
    return game


def active_game(s: Session, owner: Owner) -> Game | None:
    return s.scalar(select(Game).where(owner_clause(owner), Game.status == IN_PROGRESS))


def latest_game(s: Session, owner: Owner) -> Game | None:
    return s.scalar(
        select(Game).where(owner_clause(owner)).order_by(Game.started_at.desc(), Game.id.desc()).limit(1)
    )


def list_games(
    s: Session,
    owner: Owner,
    status: str | None,
    sort: str,
    page: int,
    page_size: int,
) -> dict[str, Any]:
    q = select(Game).where(owner_clause(owner))
    if status in (None, "", "all"):
        q = q.where(Game.status.in_(FINISHED_STATUSES))
    elif status in (*FINISHED_STATUSES, IN_PROGRESS):
        q = q.where(Game.status == status)
    else:
        raise ApiError(422, "validation_error", "Unknown status filter.")
    total = s.scalar(select(func.count()).select_from(q.subquery())) or 0
    if sort == "score":
        q = q.order_by(Game.score.desc(), Game.started_at.desc(), Game.id)
    else:
        q = q.order_by(Game.started_at.desc(), Game.id)
    items = s.scalars(q.offset((page - 1) * page_size).limit(page_size)).all()
    return {
        "items": [serialize_summary(g) for g in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


def games_started_today(s: Session, owner: Owner) -> int:
    now = clock.utcnow()
    midnight = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return s.scalar(
        select(func.count(Game.id)).where(owner_clause(owner), Game.started_at >= midnight)
    ) or 0


def games_total(s: Session, owner: Owner) -> int:
    return s.scalar(select(func.count(Game.id)).where(owner_clause(owner))) or 0


def guest_games_left(s: Session, owner: Owner, settings: Settings) -> int | None:
    """Missions a guest may still start. None = no guest limit (or not a guest)."""
    if owner.is_user or settings.guest_max_games <= 0:
        return None
    return max(0, settings.guest_max_games - games_total(s, owner))


def _seconds_to_midnight() -> int:
    now = clock.utcnow()
    tomorrow = now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp() + 86400
    return max(1, int(tomorrow - now.timestamp()))


# ---------- start ----------

def start_game(db: Database, settings: Settings, owner: Owner) -> tuple[dict[str, Any], bool]:
    cap = settings.daily_games_user if owner.is_user else settings.daily_games_guest
    for _ in range(MOVE_RETRIES):
        with db.session() as s:
            existing = active_game(s, owner)
            if existing is not None:
                return serialize_game(existing, include_moves=True), False
            if guest_games_left(s, owner, settings) == 0:
                raise ApiError(
                    403,
                    "guest_limit",
                    "Guests can play one mission. Create an account to keep playing.",
                )
            if games_started_today(s, owner) >= cap:
                raise ApiError(
                    429,
                    "daily_game_limit",
                    "Daily mission limit reached. Come back tomorrow.",
                    {"Retry-After": str(_seconds_to_midnight())},
                )
            if owner.is_user:
                profile = s.scalar(select(PlayerProfile).where(PlayerProfile.user_id == owner.id))
                character = profile.selected_character if profile else "red_shadow"
            else:
                guest = s.get(GuestSession, owner.id)
                character = guest.selected_character if guest else "red_shadow"
            entry = secrets.choice(WORDS)
            state = rules.new_game(entry, new_rng_seed())
            now = clock.utcnow()
            limit = settings.game_time_limit_seconds
            game = Game(
                started_at=now,
                deadline_at=now + timedelta(seconds=limit) if limit > 0 else None,
                user_id=owner.id if owner.is_user else None,
                guest_session_id=None if owner.is_user else owner.id,
                status=IN_PROGRESS,
                secret_word=state.secret_word,
                category=state.category,
                lives=state.lives,
                max_lives=state.max_lives,
                guessed_letters="",
                rng_seed=state.rng_seed,
                selected_character=character,
            )
            s.add(game)
            try:
                s.commit()
            except IntegrityError:
                s.rollback()
                continue
            return serialize_game(game, include_moves=True), True
    raise ApiError(409, "conflict", "Please try again.")


# ---------- moves ----------

def _apply_action(
    state: GameState,
    action: str,
    value: str | None,
    settings: Settings,
    candidate: str | None,
    left: float | None,
) -> MoveOutcome:
    p = settings.sabotage_probability
    if action == "letter":
        return rules.guess_letter(state, value, p, seconds_left=left)
    if action == "word":
        return rules.guess_word(state, value, p, seconds_left=left)
    if action == "scan":
        return rules.scan(state, value, seconds_left=left)
    if action == "hint":
        return rules.use_hint(state, candidate, seconds_left=left)
    if action == "abandon":
        return rules.abandon(state, seconds_left=left)
    if action == "timeout":
        if not rules.is_expired(left):
            raise EngineError("timer_running", "The countdown has not finished yet.", 409)
        return rules.timeout(state)
    raise ApiError(400, "bad_request", "Unknown action.")


def play(
    db: Database,
    settings: Settings,
    owner: Owner,
    game_id: str,
    action: str,
    value: str | None,
    hint_provider: HintProvider | None,
) -> dict[str, Any]:
    candidate: str | None = None
    if action == "hint":
        with db.session() as s:
            game = get_owned(s, owner, game_id)
            ok, _ = rules.hint_status(to_state(game))
            if ok and hint_provider is not None:
                try:
                    candidate = hint_provider(game.secret_word, game.category)
                except Exception:
                    candidate = None

    for attempt in range(MOVE_RETRIES):
        with db.session() as s:
            try:
                game = get_owned(s, owner, game_id, for_update=True)
                state = to_state(game)
                outcome = _apply_action(state, action, value, settings, candidate, seconds_left(game))
                apply_state(game, state)
                next_number = (
                    s.scalar(select(func.max(GameMove.move_number)).where(GameMove.game_id == game.id)) or 0
                )
                for event in outcome.events:
                    next_number += 1
                    s.add(
                        GameMove(
                            game_id=game.id,
                            move_number=next_number,
                            action=event.action,
                            input=event.input,
                            result=event.result,
                        )
                    )
                unlocked: list[dict[str, str]] = []
                if game.status in FINISHED_STATUSES:
                    unlocked = _finish(s, game)
                s.commit()
            except (StaleDataError, IntegrityError, OperationalError) as exc:
                s.rollback()
                log.info("move retry on %s (%s)", game_id, type(exc).__name__)
                time.sleep(0.03 * (attempt + 1))
                continue
            return {
                "game": serialize_game(game, include_moves=True),
                "events": [
                    {"action": e.action, "input": e.input, "result": e.result} for e in outcome.events
                ],
                "achievements_unlocked": unlocked,
            }
    raise ApiError(409, "conflict", "Another move was being saved. Please try again.")


def overdue_game_id(db: Database, owner: Owner) -> str | None:
    with db.session() as s:
        return s.scalar(
            select(Game.id).where(
                owner_clause(owner),
                Game.status == IN_PROGRESS,
                Game.deadline_at.is_not(None),
                Game.deadline_at <= clock.utcnow(),
            )
        )


def expire_overdue(db: Database, settings: Settings, owner: Owner) -> None:
    """Lazily end the owner's active mission if its countdown already ran out."""
    game_id = overdue_game_id(db, owner)
    if game_id is None:
        return
    try:
        play(db, settings, owner, game_id, "timeout", None, None)
    except EngineError as exc:
        if exc.code != "game_over":
            log.warning("timeout for %s skipped: %s", game_id, exc.code)
    except ApiError as exc:
        log.warning("timeout for %s failed: %s", game_id, exc.code)


# ---------- finishing: score, totals and achievements in the same transaction ----------

def _finish(s: Session, game: Game) -> list[dict[str, str]]:
    game.completed_at = clock.utcnow()
    if game.user_id is None:
        return []
    won = game.status == WON
    s.execute(
        update(PlayerProfile)
        .where(PlayerProfile.user_id == game.user_id)
        .values(
            total_games=PlayerProfile.total_games + 1,
            total_wins=PlayerProfile.total_wins + (1 if won else 0),
            total_losses=PlayerProfile.total_losses + (0 if won else 1),
            total_score=PlayerProfile.total_score + (game.score if won else 0),
        )
        .execution_options(synchronize_session=False)
    )
    profile = s.scalar(
        select(PlayerProfile)
        .where(PlayerProfile.user_id == game.user_id)
        .execution_options(populate_existing=True)
    )
    if profile is None:
        return []
    return award_achievements(s, game, profile)


def current_streak(s: Session, user_id: str) -> int:
    statuses = s.scalars(
        select(Game.status)
        .where(Game.user_id == user_id, Game.status.in_(FINISHED_STATUSES))
        .order_by(Game.completed_at.desc(), Game.started_at.desc())
        .limit(500)
    ).all()
    streak = 0
    for status in statuses:
        if status != WON:
            break
        streak += 1
    return streak


def achievement_candidates(game: Game, profile: PlayerProfile, streak: int) -> list[str]:
    codes: list[str] = []
    if game.status == WON:
        helped = game.scan_used or game.hint_used
        codes.append("first_escape")
        if game.lives == game.max_lives:
            codes.append("perfect_run")
        if not helped:
            codes.append("no_help_needed")
        if game.lives == 1:
            codes.append("close_call")
        if game.wrong_guesses == 0 and not helped:
            codes.append("speed_runner")
        if streak >= 5:
            codes.append("streak_5")
        if profile.total_wins >= 10:
            codes.append("survivor_10")
        if profile.total_wins >= 50:
            codes.append("survivor_50")
    if profile.total_games >= 25:
        codes.append("veteran")
    return codes


def award_achievements(s: Session, game: Game, profile: PlayerProfile) -> list[dict[str, str]]:
    assert game.user_id is not None
    streak = current_streak(s, game.user_id) if game.status == WON else 0
    candidates = achievement_candidates(game, profile, streak)
    if not candidates:
        return []
    owned = set(
        s.scalars(
            select(Achievement.code)
            .join(UserAchievement, UserAchievement.achievement_id == Achievement.id)
            .where(UserAchievement.user_id == game.user_id)
        )
    )
    new_codes = [c for c in candidates if c not in owned]
    if not new_codes:
        return []
    rows = {a.code: a for a in s.scalars(select(Achievement).where(Achievement.code.in_(new_codes)))}
    unlocked = []
    for code in new_codes:
        ach = rows.get(code)
        if ach is None:
            continue
        s.add(UserAchievement(user_id=game.user_id, achievement_id=ach.id, game_id=game.id))
        unlocked.append({"code": ach.code, "name": ach.name, "description": ach.description})
    return unlocked