from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from ..config import Settings
from ..deps import Owner, client_ip, get_limiter, get_session, get_settings, optional_owner, set_cookie
from ..errors import ApiError
from ..ratelimit import RateLimiter
from ..services import accounts
from ..services.profiles import serialize_guest

router = APIRouter(prefix="/guest", tags=["guest"])


@router.post("/session", status_code=201)
def create_session(
    request: Request,
    response: Response,
    owner: Owner | None = Depends(optional_owner),
    s: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    limiter: RateLimiter = Depends(get_limiter),
) -> dict:
    if owner is not None and owner.is_user:
        raise ApiError(409, "already_logged_in", "You are already logged in.")
    if owner is not None and owner.guest is not None:
        response.status_code = 200
        return {"guest": serialize_guest(owner.guest)}
    limiter.hit(f"guest:ip:{client_ip(request)}", settings.guest_sessions_per_hour, 3600)
    guest, token = accounts.create_guest(s, settings)
    set_cookie(response, settings, settings.guest_cookie, token, settings.guest_hours * 3600)
    return {"guest": serialize_guest(guest)}


@router.get("/me")
def guest_me(owner: Owner | None = Depends(optional_owner)) -> dict:
    if owner is None or owner.guest is None:
        raise ApiError(401, "not_authenticated", "No guest session.")
    return {"guest": serialize_guest(owner.guest)}
