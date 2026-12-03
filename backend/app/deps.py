from __future__ import annotations

import ipaddress
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import timedelta
from typing import Literal

from fastapi import Depends, Request, Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import clock
from .config import Settings
from .db import Database
from .emailer import Mailer
from .errors import ApiError
from .hints import HintProvider
from .models import AuthSession, GuestSession, PlayerProfile, User
from .ratelimit import RateLimiter
from .security import hash_token


@dataclass
class Owner:
    kind: Literal["user", "guest"]
    id: str
    user: User | None = None
    profile: PlayerProfile | None = None
    guest: GuestSession | None = None
    auth_session: AuthSession | None = None

    @property
    def is_user(self) -> bool:
        return self.kind == "user"

    @property
    def rate_key(self) -> str:
        return f"{self.kind}:{self.id}"


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_database(request: Request) -> Database:
    return request.app.state.db


def get_limiter(request: Request) -> RateLimiter:
    return request.app.state.limiter


def get_mailer(request: Request) -> Mailer:
    return request.app.state.mailer


def get_hint_provider(request: Request) -> HintProvider:
    return request.app.state.hint_provider


def get_session(request: Request) -> Iterator[Session]:
    s = request.app.state.db.session()
    try:
        yield s
    finally:
        s.close()


def client_ip(request: Request) -> str:
    settings: Settings = request.app.state.settings
    peer = request.client.host if request.client else "0.0.0.0"
    if not settings.trusted_proxies or not _ip_in(peer, settings.trusted_proxies):
        return peer
    forwarded = request.headers.get("x-forwarded-for", "")
    hops = [h.strip() for h in forwarded.split(",") if h.strip()]
    for hop in reversed(hops):
        if not _ip_in(hop, settings.trusted_proxies):
            return hop
    return hops[0] if hops else peer


def _ip_in(ip: str, networks: list[str]) -> bool:
    try:
        addr = ipaddress.ip_address(ip)
    except ValueError:
        return False
    for net in networks:
        try:
            if addr in ipaddress.ip_network(net, strict=False):
                return True
        except ValueError:
            continue
    return False


def _load_user(request: Request, s: Session, settings: Settings) -> Owner | None:
    token = request.cookies.get(settings.session_cookie)
    if not token:
        return None
    now = clock.utcnow()
    auth = s.scalar(
        select(AuthSession).where(
            AuthSession.token_hash == hash_token(settings.secret_key, token),
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > now,
        )
    )
    if auth is None:
        return None
    user = s.get(User, auth.user_id)
    if user is None or user.profile is None:
        return None
    return Owner("user", user.id, user=user, profile=user.profile, auth_session=auth)


def _load_guest(request: Request, s: Session, settings: Settings) -> Owner | None:
    token = request.cookies.get(settings.guest_cookie)
    if not token:
        return None
    guest = s.scalar(
        select(GuestSession).where(GuestSession.token_hash == hash_token(settings.secret_key, token))
    )
    if guest is None:
        return None
    now = clock.utcnow()
    if guest.expires_at <= now:
        s.execute(delete(GuestSession).where(GuestSession.id == guest.id))
        s.commit()
        return None
    guest.last_seen_at = now
    guest.expires_at = now + timedelta(hours=settings.guest_hours)
    s.commit()
    return Owner("guest", guest.id, guest=guest)


def optional_owner(
    request: Request,
    s: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> Owner | None:
    return _load_user(request, s, settings) or _load_guest(request, s, settings)


def require_owner(owner: Owner | None = Depends(optional_owner)) -> Owner:
    if owner is None:
        raise ApiError(401, "not_authenticated", "Please log in or play as a guest.")
    return owner


def optional_user(
    request: Request,
    s: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> Owner | None:
    return _load_user(request, s, settings)


def require_user(
    request: Request,
    s: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> Owner:
    owner = _load_user(request, s, settings)
    if owner is not None:
        return owner
    if _load_guest(request, s, settings) is not None:
        raise ApiError(403, "account_required", "Create an account to save your progress.")
    raise ApiError(401, "not_authenticated", "Please log in.")


def set_cookie(
    response: Response,
    settings: Settings,
    name: str,
    value: str,
    max_age: int | None,
) -> None:
    response.set_cookie(
        name,
        value,
        max_age=max_age,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
        domain=settings.cookie_domain,
    )


def clear_cookie(response: Response, settings: Settings, name: str) -> None:
    response.delete_cookie(
        name,
        path="/",
        domain=settings.cookie_domain,
        secure=settings.cookie_secure,
        httponly=True,
        samesite="lax",
    )
