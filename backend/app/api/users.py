from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from ..config import Settings
from ..db import Database
from ..deps import (
    Owner,
    clear_cookie,
    get_database,
    get_mailer,
    get_session,
    get_settings,
    optional_owner,
    require_owner,
    require_user,
)
from ..emailer import Mailer
from ..errors import ApiError
from ..services import accounts
from ..services.games import expire_overdue, guest_games_left
from ..services.profiles import serialize_guest, serialize_profile, summary
from .schemas import CharacterIn, CountryIn, DeleteAccountIn, PasswordChangeIn, PreferencesIn, UsernameIn

router = APIRouter(prefix="/users", tags=["users"])


def _out(owner: Owner) -> dict:
    if owner.is_user:
        assert owner.user is not None and owner.profile is not None
        return {"user": serialize_profile(owner.user, owner.profile)}
    assert owner.guest is not None
    return {"guest": serialize_guest(owner.guest)}


@router.get("/me")
def get_me(owner: Owner = Depends(require_user)) -> dict:
    return _out(owner)


@router.get("/me/summary")
def get_summary(
    owner: Owner = Depends(require_owner),
    s: Session = Depends(get_session),
    db: Database = Depends(get_database),
    settings: Settings = Depends(get_settings),
) -> dict:
    s.rollback()
    expire_overdue(db, settings, owner)
    if owner.profile is not None:
        s.refresh(owner.profile)
    return summary(s, owner, guest_games_left(s, owner, settings))


@router.get("/username-available")
def username_available(
    name: str = Query(default="", max_length=64),
    s: Session = Depends(get_session),
    owner: Owner | None = Depends(optional_owner),
) -> dict:
    try:
        clean = accounts.validate_username(name)
    except ApiError as err:
        return {"available": False, "code": err.code}
    exclude = owner.id if owner is not None and owner.is_user else None
    taken = accounts.username_taken(s, clean, exclude_user_id=exclude)
    return {"available": not taken, "code": "username_taken" if taken else None}


@router.patch("/me/username")
def change_username(body: UsernameIn, owner: Owner = Depends(require_user), s: Session = Depends(get_session)) -> dict:
    assert owner.profile is not None
    accounts.change_username(s, owner.profile, body.username)
    return _out(owner)


@router.patch("/me/password")
def change_password(
    body: PasswordChangeIn,
    owner: Owner = Depends(require_user),
    s: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
    mailer: Mailer = Depends(get_mailer),
) -> dict:
    assert owner.user is not None
    accounts.change_password(
        s,
        settings,
        mailer,
        user=owner.user,
        current_session_id=owner.auth_session.id if owner.auth_session else None,
        current_password=body.current_password,
        new_password=body.new_password,
        confirm_password=body.confirm_password,
    )
    return {"ok": True}


@router.patch("/me/character")
def change_character(body: CharacterIn, owner: Owner = Depends(require_owner), s: Session = Depends(get_session)) -> dict:
    character = accounts.validate_character(body.character)
    target = owner.profile if owner.is_user else owner.guest
    assert target is not None
    target.selected_character = character
    s.commit()
    return _out(owner)


@router.patch("/me/country")
def change_country(body: CountryIn, owner: Owner = Depends(require_owner), s: Session = Depends(get_session)) -> dict:
    code = accounts.validate_country(body.country_code)
    target = owner.profile if owner.is_user else owner.guest
    assert target is not None
    target.country_code = code
    s.commit()
    return _out(owner)


@router.patch("/me/preferences")
def change_preferences(body: PreferencesIn, owner: Owner = Depends(require_owner), s: Session = Depends(get_session)) -> dict:
    changes = body.model_dump(exclude_unset=True)
    target = owner.profile if owner.is_user else owner.guest
    assert target is not None
    language = changes.pop("language", None)
    if language is not None:
        target.language = accounts.validate_language(language)
    if changes:
        target.preferences = accounts.clean_preferences(target.preferences, changes)
    s.commit()
    return _out(owner)


@router.delete("/me")
def delete_me(
    body: DeleteAccountIn,
    response: Response,
    owner: Owner = Depends(require_user),
    s: Session = Depends(get_session),
    settings: Settings = Depends(get_settings),
) -> dict:
    assert owner.user is not None
    accounts.delete_account(s, user=owner.user, password=body.password, confirm_username=body.confirm_username)
    clear_cookie(response, settings, settings.session_cookie)
    return {"ok": True}