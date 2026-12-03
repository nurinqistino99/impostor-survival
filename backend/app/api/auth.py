from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from ..config import Settings
from ..db import Database
from ..deps import (
    Owner,
    clear_cookie,
    client_ip,
    get_database,
    get_limiter,
    get_mailer,
    get_session,
    get_settings,
    optional_user,
    require_user,
    set_cookie,
)
from ..emailer import Mailer
from ..errors import ApiError
from ..models import User
from ..ratelimit import RateLimiter
from ..services import accounts
from ..services.accounts import revoke_sessions
from ..services.profiles import serialize_profile
from ..turnstile import verify as verify_turnstile
from .schemas import ForgotIn, LoginIn, LogoutAllIn, RegisterIn, ResetIn

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", status_code=201)
def register(
    body: RegisterIn,
    request: Request,
    response: Response,
    db: Database = Depends(get_database),
    s: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    limiter: RateLimiter = Depends(get_limiter),
) -> dict:
    ip = client_ip(request)
    limiter.hit(f"register:ip:{ip}", settings.register_per_hour, 3600)
    verify_turnstile(settings, body.turnstile_token, ip)
    user, profile, token, max_age = accounts.register(
        db,
        settings,
        limiter,
        username=body.username,
        email=body.email,
        password=body.password,
        confirm_password=body.confirm_password,
        ip=ip,
        guest_token=request.cookies.get(settings.guest_cookie),
    )
    set_cookie(response, settings, settings.session_cookie, token, max_age)
    clear_cookie(response, settings, settings.guest_cookie)
    fresh = s.get(User, user.id)
    assert fresh is not None
    return {"user": serialize_profile(fresh, fresh.profile)}


@router.post("/login")
def login(
    body: LoginIn,
    request: Request,
    response: Response,
    db: Database = Depends(get_database),
    s: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    limiter: RateLimiter = Depends(get_limiter),
) -> dict:
    ip = client_ip(request)
    limiter.hit(f"login:ip:{ip}", settings.login_per_minute, 60)
    previous_token = request.cookies.get(settings.session_cookie)
    user, token, max_age = accounts.login(
        db,
        settings,
        limiter,
        identifier=body.identifier,
        password=body.password,
        remember=body.remember,
        ip=ip,
    )
    accounts.logout(s, settings, previous_token)
    set_cookie(response, settings, settings.session_cookie, token, max_age)
    fresh = s.get(User, user.id)
    assert fresh is not None
    return {"user": serialize_profile(fresh, fresh.profile)}


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    s: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> dict:
    accounts.logout(s, settings, request.cookies.get(settings.session_cookie))
    clear_cookie(response, settings, settings.session_cookie)
    return {"ok": True}


@router.post("/logout-all")
def logout_all(
    response: Response,
    body: LogoutAllIn | None = None,
    owner: Owner = Depends(require_user),
    s: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> dict:
    include_current = bool(body and body.include_current)
    keep = None if include_current else (owner.auth_session.id if owner.auth_session else None)
    count = revoke_sessions(s, owner.id, keep_session_id=keep)
    s.commit()
    if include_current:
        clear_cookie(response, settings, settings.session_cookie)
    return {"ok": True, "revoked": count}


@router.post("/forgot-password")
def forgot_password(
    body: ForgotIn,
    request: Request,
    db: Database = Depends(get_database),
    settings: Settings = Depends(get_settings),
    limiter: RateLimiter = Depends(get_limiter),
    mailer: Mailer = Depends(get_mailer),
) -> dict:
    ip = client_ip(request)
    if not settings.reset_enabled:
        raise ApiError(409, "reset_disabled", "Password reset is off. Add an email in Settings.")
    verify_turnstile(settings, body.turnstile_token, ip)
    accounts.forgot_password(db, settings, limiter, mailer, email=body.email, ip=ip)
    return {
        "code": "reset_requested",
        "message": "If that email is registered, a reset link has been sent.",
    }


@router.post("/reset-password")
def reset_password(
    body: ResetIn,
    db: Database = Depends(get_database),
    settings: Settings = Depends(get_settings),
) -> dict:
    accounts.reset_password(
        db, settings, token=body.token, password=body.password, confirm_password=body.confirm_password
    )
    return {"ok": True}


@router.get("/me")
def me(owner: Owner | None = Depends(optional_user)) -> dict:
    if owner is None or owner.user is None or owner.profile is None:
        raise ApiError(401, "not_authenticated", "Please log in.")
    return {"user": serialize_profile(owner.user, owner.profile)}
