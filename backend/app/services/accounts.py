from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .. import clock
from ..config import Settings
from ..constants import (
    CHARACTERS,
    COUNTRY_CODES,
    DEFAULT_CHARACTER,
    DEFAULT_LANGUAGE,
    DISPOSABLE_EMAIL_DOMAINS,
    EMAIL_RE,
    LANGUAGES,
    PASSWORD_MAX,
    PASSWORD_MIN,
    PREFERENCE_DEFAULTS,
    USERNAME_CHANGES_PER_DAY,
    USERNAME_RE,
)
from ..db import Database
from ..emailer import Mailer
from ..errors import ApiError
from ..models import AuthSession, GuestSession, PasswordResetToken, PlayerProfile, User
from ..ratelimit import RateLimiter
from ..security import (
    hash_password,
    hash_token,
    new_guest_name,
    new_player_id,
    new_token,
    verify_password,
)

security_log = logging.getLogger("impostor.security")

RESET_MINUTES = 30
PLAYER_ID_ATTEMPTS = 20


# ---------- validation ----------

def normalize_email(raw: str) -> str:
    email = (raw or "").strip().lower()
    if len(email) > 254 or not EMAIL_RE.match(email):
        raise ApiError(422, "invalid_email", "Enter a valid email address.")
    return email


def validate_username(raw: str) -> str:
    name = (raw or "").strip()
    if not USERNAME_RE.match(name):
        raise ApiError(
            422, "invalid_username", "Username must be 3-20 letters, numbers or underscores."
        )
    return name


def validate_password(password: str, confirm: str | None = None) -> None:
    if not isinstance(password, str) or len(password) < PASSWORD_MIN:
        raise ApiError(422, "weak_password", f"Access code must be at least {PASSWORD_MIN} characters.")
    if len(password) > PASSWORD_MAX:
        raise ApiError(422, "weak_password", f"Access code must be at most {PASSWORD_MAX} characters.")
    if confirm is not None and password != confirm:
        raise ApiError(422, "password_mismatch", "The access codes do not match.")


def validate_character(value: str) -> str:
    if value not in CHARACTERS:
        raise ApiError(422, "invalid_character", "Unknown character.")
    return value


def validate_country(value: str | None) -> str | None:
    if value is None or value == "":
        return None
    code = value.strip().upper()
    if code not in COUNTRY_CODES:
        raise ApiError(422, "invalid_country", "Unknown country code.")
    return code


def validate_language(value: str) -> str:
    if value not in LANGUAGES:
        raise ApiError(422, "invalid_language", "Unsupported language.")
    return value


def clean_preferences(current: dict[str, Any] | None, changes: dict[str, Any]) -> dict[str, Any]:
    merged: dict[str, Any] = dict(PREFERENCE_DEFAULTS)
    merged.update(current or {})
    for key, value in changes.items():
        if key not in PREFERENCE_DEFAULTS:
            raise ApiError(422, "invalid_preference", f"Unknown preference: {key}.")
        if key == "volume":
            if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= 100:
                raise ApiError(422, "invalid_preference", "Volume must be 0-100.")
        elif key == "reduce_motion":
            if value is not None and not isinstance(value, bool):
                raise ApiError(422, "invalid_preference", "reduce_motion must be true, false or null.")
        elif not isinstance(value, bool):
            raise ApiError(422, "invalid_preference", f"{key} must be true or false.")
        merged[key] = value
    return merged


def username_taken(s: Session, name: str, exclude_user_id: str | None = None) -> bool:
    q = select(PlayerProfile.id).where(func.lower(PlayerProfile.username) == name.lower())
    if exclude_user_id:
        q = q.where(PlayerProfile.user_id != exclude_user_id)
    return s.scalar(q) is not None


# ---------- sessions ----------

def create_auth_session(s: Session, settings: Settings, user_id: str, remember: bool) -> tuple[str, int | None]:
    token = new_token()
    now = clock.utcnow()
    lifetime = timedelta(days=settings.remember_days) if remember else timedelta(hours=settings.session_hours)
    s.add(
        AuthSession(
            user_id=user_id,
            token_hash=hash_token(settings.secret_key, token),
            remember=remember,
            created_at=now,
            expires_at=now + lifetime,
        )
    )
    return token, int(lifetime.total_seconds()) if remember else None


def revoke_sessions(s: Session, user_id: str, keep_session_id: str | None = None) -> int:
    q = (
        update(AuthSession)
        .where(AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None))
        .values(revoked_at=clock.utcnow())
    )
    if keep_session_id:
        q = q.where(AuthSession.id != keep_session_id)
    return s.execute(q).rowcount  # type: ignore[attr-defined]


def create_guest(s: Session, settings: Settings) -> tuple[GuestSession, str]:
    purge_expired_guests(s)
    token = new_token()
    now = clock.utcnow()
    guest = GuestSession(
        token_hash=hash_token(settings.secret_key, token),
        display_name=new_guest_name(),
        selected_character=DEFAULT_CHARACTER,
        country_code=None,
        language=DEFAULT_LANGUAGE,
        preferences=dict(PREFERENCE_DEFAULTS),
        created_at=now,
        last_seen_at=now,
        expires_at=now + timedelta(hours=settings.guest_hours),
    )
    s.add(guest)
    s.commit()
    return guest, token


def purge_expired_guests(s: Session) -> int:
    result = s.execute(delete(GuestSession).where(GuestSession.expires_at <= clock.utcnow()))
    return result.rowcount  # type: ignore[attr-defined]


# ---------- register / login ----------

def register(
    db: Database,
    settings: Settings,
    limiter: RateLimiter,
    *,
    username: str,
    email: str,
    password: str,
    confirm_password: str,
    ip: str,
    guest_token: str | None,
) -> tuple[User, PlayerProfile, str, int | None]:
    name = validate_username(username)
    mail = normalize_email(email)
    validate_password(password, confirm_password)
    domain = mail.rsplit("@", 1)[1]
    if domain in DISPOSABLE_EMAIL_DOMAINS:
        raise ApiError(422, "disposable_email", "Please use a permanent email address.")
    count, retry = limiter.peek(f"accounts_ip_day:{ip}", 86400)
    if count >= settings.accounts_per_ip_day:
        raise ApiError(429, "account_limit", "Too many accounts created. Try again later.", {"Retry-After": str(retry)})

    password_hash = hash_password(password)
    for _ in range(PLAYER_ID_ATTEMPTS):
        with db.session() as s:
            if username_taken(s, name):
                raise ApiError(409, "username_taken", "That username is taken.")
            if s.scalar(select(User.id).where(User.email == mail)) is not None:
                raise ApiError(409, "registration_unavailable", "Unable to register with those details.")
            player_id = new_player_id()
            if s.scalar(select(PlayerProfile.id).where(PlayerProfile.player_id == player_id)):
                continue
            character, country, language = DEFAULT_CHARACTER, None, DEFAULT_LANGUAGE
            guest = None
            if guest_token:
                guest = s.scalar(
                    select(GuestSession).where(
                        GuestSession.token_hash == hash_token(settings.secret_key, guest_token),
                        GuestSession.expires_at > clock.utcnow(),
                    )
                )
                if guest is not None:
                    character, country, language = guest.selected_character, guest.country_code, guest.language
            try:
                user = User(id=str(uuid.uuid4()), email=mail, password_hash=password_hash)
                s.add(user)
                profile = PlayerProfile(
                    user=user,
                    player_id=player_id,
                    username=name,
                    selected_character=character,
                    country_code=country,
                    language=language,
                    preferences=dict(PREFERENCE_DEFAULTS),
                    username_changed_at=[],
                )
                s.add(profile)
                s.flush()
                if guest is not None:
                    s.delete(guest)
                token, max_age = create_auth_session(s, settings, user.id, remember=False)
                s.commit()
            except IntegrityError:
                s.rollback()
                if username_taken(s, name):
                    raise ApiError(409, "username_taken", "That username is taken.")
                if s.scalar(select(User.id).where(User.email == mail)) is not None:
                    raise ApiError(409, "registration_unavailable", "Unable to register with those details.")
                continue
            limiter.increment(f"accounts_ip_day:{ip}", 86400)
            security_log.info("account registered player_id=%s ip=%s", player_id, ip)
            return user, profile, token, max_age
    raise ApiError(503, "player_id_unavailable", "Could not create a player ID. Please try again.")


def login(
    db: Database,
    settings: Settings,
    limiter: RateLimiter,
    *,
    identifier: str,
    password: str,
    remember: bool,
    ip: str,
) -> tuple[User, str, int | None]:
    ident = (identifier or "").strip()
    ip_threshold = settings.lockout_threshold * 4
    limiter.check(f"loginfail:ip:{ip}", ip_threshold, settings.lockout_seconds, "too_many_attempts")
    with db.session() as s:
        if "@" in ident:
            user = s.scalar(select(User).where(User.email == ident.lower()))
        else:
            profile = s.scalar(select(PlayerProfile).where(func.lower(PlayerProfile.username) == ident.lower()))
            user = s.get(User, profile.user_id) if profile else None
        account_key = f"loginfail:acct:{user.id if user else ident.lower()}:{ip}"
        limiter.check(account_key, settings.lockout_threshold, settings.lockout_seconds, "too_many_attempts")
        ok = verify_password(user.password_hash if user else None, password or "")
        if not ok or user is None:
            fails, _ = limiter.increment(account_key, settings.lockout_seconds)
            limiter.increment(f"loginfail:ip:{ip}", settings.lockout_seconds)
            security_log.warning("login failed ip=%s known_account=%s fails=%d", ip, user is not None, fails)
            if fails >= settings.lockout_threshold:
                security_log.warning("account locked ip=%s", ip)
            delay = min(settings.login_delay_base * (2 ** (fails - 1)), settings.login_delay_max)
            if delay > 0:
                time.sleep(delay)
            raise ApiError(401, "invalid_credentials", "Those crew details are not correct.")
        limiter.reset(account_key, settings.lockout_seconds)
        token, max_age = create_auth_session(s, settings, user.id, remember)
        s.commit()
        return user, token, max_age


def logout(s: Session, settings: Settings, token: str | None) -> None:
    if not token:
        return
    s.execute(
        update(AuthSession)
        .where(AuthSession.token_hash == hash_token(settings.secret_key, token), AuthSession.revoked_at.is_(None))
        .values(revoked_at=clock.utcnow())
    )
    s.commit()


# ---------- password reset ----------

def forgot_password(
    db: Database,
    settings: Settings,
    limiter: RateLimiter,
    mailer: Mailer,
    *,
    email: str,
    ip: str,
) -> None:
    limiter.hit(f"forgot:ip:{ip}", settings.forgot_per_hour_ip, 3600)
    try:
        mail = normalize_email(email)
    except ApiError:
        return
    limiter.hit(f"forgot:email:{mail}", settings.forgot_per_hour_email, 3600)
    with db.session() as s:
        user = s.scalar(select(User).where(User.email == mail))
        if user is None:
            security_log.info("password reset requested for unknown email ip=%s", ip)
            return
        token = new_token()
        s.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=hash_token(settings.secret_key, token),
                expires_at=clock.utcnow() + timedelta(minutes=RESET_MINUTES),
            )
        )
        s.commit()
        profile = user.profile
        link = f"{settings.frontend_url}/reset-password?token={token}"
        mailer.send(user.email, "reset", profile.language, username=profile.username, link=link)
        security_log.info("password reset issued player_id=%s ip=%s", profile.player_id, ip)


def reset_password(
    db: Database,
    settings: Settings,
    *,
    token: str,
    password: str,
    confirm_password: str,
) -> None:
    validate_password(password, confirm_password)
    with db.session() as s:
        row = s.scalar(
            select(PasswordResetToken).where(
                PasswordResetToken.token_hash == hash_token(settings.secret_key, token or "")
            )
        )
        if row is None:
            raise ApiError(400, "reset_token_invalid", "This reset link is not valid.")
        if row.used_at is not None:
            raise ApiError(400, "reset_token_used", "This reset link was already used.")
        if row.expires_at <= clock.utcnow():
            raise ApiError(400, "reset_token_expired", "This reset link has expired.")
        user = s.get(User, row.user_id)
        if user is None:
            raise ApiError(400, "reset_token_invalid", "This reset link is not valid.")
        claimed = s.execute(
            update(PasswordResetToken)
            .where(PasswordResetToken.id == row.id, PasswordResetToken.used_at.is_(None))
            .values(used_at=clock.utcnow())
        ).rowcount  # type: ignore[attr-defined]
        if claimed != 1:
            raise ApiError(400, "reset_token_used", "This reset link was already used.")
        user.password_hash = hash_password(password)
        revoke_sessions(s, user.id)
        s.commit()
        security_log.info("password reset completed user=%s", user.id)


# ---------- profile changes ----------

def change_password(
    s: Session,
    settings: Settings,
    mailer: Mailer,
    *,
    user: User,
    current_session_id: str | None,
    current_password: str,
    new_password: str,
    confirm_password: str,
) -> None:
    if not verify_password(user.password_hash, current_password or ""):
        raise ApiError(403, "wrong_password", "Your current access code is not correct.")
    validate_password(new_password, confirm_password)
    if verify_password(user.password_hash, new_password):
        raise ApiError(422, "password_reused", "Choose a new access code that is different.")
    user.password_hash = hash_password(new_password)
    revoke_sessions(s, user.id, keep_session_id=current_session_id)
    s.commit()
    profile = user.profile
    mailer.send(user.email, "password_changed", profile.language, username=profile.username)
    security_log.info("password changed user=%s", user.id)


def change_username(s: Session, profile: PlayerProfile, new_name: str) -> PlayerProfile:
    name = validate_username(new_name)
    if name == profile.username:
        return profile
    now = clock.utcnow()
    recent = [t for t in (profile.username_changed_at or []) if _parse(t) > now - timedelta(days=1)]
    if len(recent) >= USERNAME_CHANGES_PER_DAY:
        raise ApiError(429, "username_change_limit", "You can change your username 3 times per day.")
    if username_taken(s, name, exclude_user_id=profile.user_id):
        raise ApiError(409, "username_taken", "That username is taken.")
    profile.username = name
    profile.username_changed_at = recent + [now.isoformat()]
    try:
        s.commit()
    except IntegrityError:
        s.rollback()
        raise ApiError(409, "username_taken", "That username is taken.")
    return profile


def _parse(value: str) -> datetime:
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return datetime.min


def delete_account(s: Session, *, user: User, password: str, confirm_username: str) -> None:
    if not verify_password(user.password_hash, password or ""):
        raise ApiError(403, "wrong_password", "Your current access code is not correct.")
    if (confirm_username or "").strip() != user.profile.username:
        raise ApiError(422, "username_confirmation_mismatch", "Type your username exactly to confirm.")
    s.delete(user)
    s.commit()
    security_log.info("account deleted user=%s", user.id)
