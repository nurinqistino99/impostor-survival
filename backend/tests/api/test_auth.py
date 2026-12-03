from __future__ import annotations

import re

import pytest
from sqlalchemy import select

from app import clock
from app.models import AuthSession, PasswordResetToken, PlayerProfile, User
from app.services import accounts

from .helpers import PASSWORD, profile_of, register, start, user_of


def _reg(client, **over):
    body = {"username": "pilot", "email": "pilot@example.com", "password": PASSWORD, "confirm_password": PASSWORD}
    body.update(over)
    return client.post("/auth/register", json=body)


@pytest.mark.parametrize(
    "over,code",
    [
        ({"username": "ab"}, "invalid_username"),
        ({"username": "a" * 21}, "invalid_username"),
        ({"username": "bad name"}, "invalid_username"),
        ({"email": "not-an-email"}, "invalid_email"),
        ({"password": "short", "confirm_password": "short"}, "weak_password"),
        ({"confirm_password": "Different1!"}, "password_mismatch"),
        ({"email": "x@mailinator.com"}, "disposable_email"),
    ],
)
def test_register_validation(client, over, code):
    r = _reg(client, **over)
    assert r.status_code == 422
    assert r.json() == {"code": code, "message": r.json()["message"]}


def test_register_creates_hashed_user_and_session(client, app):
    r = _reg(client, email="  Pilot@Example.COM ")
    assert r.status_code == 201
    user = r.json()["user"]
    assert re.fullmatch(r"IMP-\d{6}", user["player_id"])
    assert user["email"] == "pilot@example.com"
    set_cookie = r.headers.get("set-cookie", "")
    assert "imp_session=" in set_cookie and "HttpOnly" in set_cookie and "samesite=lax" in set_cookie.lower()
    stored = user_of(app, "pilot@example.com")
    assert stored.password_hash.startswith("$argon2") and PASSWORD not in stored.password_hash
    assert client.get("/auth/me").json()["user"]["username"] == "pilot"
    with app.state.db.session() as s:
        token_hashes = s.scalars(select(AuthSession.token_hash)).all()
    assert client.cookies.get("imp_session") not in token_hashes


def test_duplicate_username_and_email(client_factory):
    a, b, c = client_factory(), client_factory(), client_factory()
    assert _reg(a).status_code == 201
    r = _reg(b, username="PILOT", email="other@example.com")
    assert r.status_code == 409 and r.json()["code"] == "username_taken"
    r = _reg(c, username="someone", email="PILOT@example.com")
    assert r.status_code == 409 and r.json()["code"] == "registration_unavailable"
    assert "exists" not in r.json()["message"].lower()


def test_login_logout(client_factory, app):
    a = client_factory()
    register(a, "captain", "captain@example.com")
    a.post("/auth/logout")
    assert a.get("/auth/me").status_code == 401
    for ident in ("captain@example.com", "CAPTAIN"):
        r = a.post("/auth/login", json={"identifier": ident, "password": PASSWORD})
        assert r.status_code == 200, r.text
    r = a.post("/auth/login", json={"identifier": "captain", "password": "wrong-password"})
    assert r.status_code == 401 and r.json()["code"] == "invalid_credentials"
    r2 = a.post("/auth/login", json={"identifier": "nobody", "password": "wrong-password"})
    assert r2.json() == r.json()
    a.post("/auth/logout")
    with app.state.db.session() as s:
        assert all(row.revoked_at is not None for row in s.scalars(select(AuthSession)))


def test_remember_me_sets_persistent_cookie(client):
    register(client, "remy", "remy@example.com")
    client.post("/auth/logout")
    r = client.post("/auth/login", json={"identifier": "remy", "password": PASSWORD, "remember": True})
    assert "max-age" in r.headers["set-cookie"].lower()
    client.post("/auth/logout")
    r = client.post("/auth/login", json={"identifier": "remy", "password": PASSWORD, "remember": False})
    assert "max-age" not in r.headers["set-cookie"].lower()


def test_logout_all_devices(client_factory):
    a, b = client_factory(), client_factory()
    register(a, "multi", "multi@example.com")
    assert b.post("/auth/login", json={"identifier": "multi", "password": PASSWORD}).status_code == 200
    r = a.post("/auth/logout-all", json={})
    assert r.status_code == 200 and r.json()["revoked"] == 1
    assert b.get("/auth/me").status_code == 401
    assert a.get("/auth/me").status_code == 200
    a.post("/auth/logout-all", json={"include_current": True})
    assert a.get("/auth/me").status_code == 401


def test_forgot_password_identical_and_reset_flow(client_factory, app):
    a = client_factory()
    register(a, "resetme", "resetme@example.com")
    other = client_factory()
    assert other.post("/auth/login", json={"identifier": "resetme", "password": PASSWORD}).status_code == 200
    r1 = a.post("/auth/forgot-password", json={"email": "resetme@example.com"})
    r2 = a.post("/auth/forgot-password", json={"email": "ghost@example.com"})
    assert r1.status_code == r2.status_code == 200
    assert r1.json() == r2.json()
    outbox = app.state.mailer.outbox
    assert len(outbox) == 1
    token = re.search(r"token=([\w-]+)", outbox[0].get_content()).group(1)
    with app.state.db.session() as s:
        stored = s.scalars(select(PasswordResetToken.token_hash)).all()
    assert token not in stored
    new_pw = "BrandNew123!"
    r = a.post("/auth/reset-password", json={"token": token, "password": new_pw, "confirm_password": new_pw})
    assert r.status_code == 200
    assert other.get("/auth/me").status_code == 401
    r = a.post("/auth/reset-password", json={"token": token, "password": new_pw, "confirm_password": new_pw})
    assert r.status_code == 400 and r.json()["code"] == "reset_token_used"
    assert a.post("/auth/login", json={"identifier": "resetme", "password": new_pw}).status_code == 200


def test_reset_token_expires(client, app):
    register(client, "expiry", "expiry@example.com")
    client.post("/auth/forgot-password", json={"email": "expiry@example.com"})
    token = re.search(r"token=([\w-]+)", app.state.mailer.outbox[-1].get_content()).group(1)
    clock.advance(31 * 60)
    r = client.post("/auth/reset-password", json={"token": token, "password": "BrandNew123!", "confirm_password": "BrandNew123!"})
    assert r.status_code == 400 and r.json()["code"] == "reset_token_expired"
    r = client.post("/auth/reset-password", json={"token": "nope", "password": "BrandNew123!", "confirm_password": "BrandNew123!"})
    assert r.json()["code"] == "reset_token_invalid"


def test_username_change_limit_and_player_id_permanent(client, app):
    user = register(client, "first_name", "rename@example.com")
    pid = user["player_id"]
    for name in ("second", "third", "fourth"):
        r = client.patch("/users/me/username", json={"username": name})
        assert r.status_code == 200, r.text
        assert r.json()["user"]["player_id"] == pid
    r = client.patch("/users/me/username", json={"username": "fifth"})
    assert r.status_code == 429 and r.json()["code"] == "username_change_limit"
    clock.advance(86400 + 5)
    assert client.patch("/users/me/username", json={"username": "fifth"}).status_code == 200
    assert profile_of(app, "fifth").player_id == pid


def test_username_availability(client_factory):
    a, b = client_factory(), client_factory()
    register(a, "taken_name", "t1@example.com")
    register(b, "free_name", "t2@example.com")
    assert b.get("/users/username-available?name=TAKEN_name").json() == {"available": False, "code": "username_taken"}
    assert b.get("/users/username-available?name=brand_new").json()["available"] is True
    assert b.get("/users/username-available?name=x").json()["code"] == "invalid_username"
    assert b.patch("/users/me/username", json={"username": "Taken_Name"}).status_code == 409


def test_change_password(client_factory, app):
    a, b = client_factory(), client_factory()
    register(a, "changer", "changer@example.com")
    b.post("/auth/login", json={"identifier": "changer", "password": PASSWORD})
    body = {"current_password": "wrong-one", "new_password": "Another123!", "confirm_password": "Another123!"}
    r = a.patch("/users/me/password", json=body)
    assert r.status_code == 403 and r.json()["code"] == "wrong_password"
    body = {"current_password": PASSWORD, "new_password": PASSWORD, "confirm_password": PASSWORD}
    assert a.patch("/users/me/password", json=body).json()["code"] == "password_reused"
    body = {"current_password": PASSWORD, "new_password": "Another123!", "confirm_password": "Another123!"}
    assert a.patch("/users/me/password", json=body).status_code == 200
    assert a.get("/auth/me").status_code == 200
    assert b.get("/auth/me").status_code == 401
    assert "changed" in app.state.mailer.outbox[-1]["Subject"].lower()


def test_delete_account(client_factory, app):
    a, viewer = client_factory(), client_factory()
    register(a, "leaver", "leaver@example.com")
    start(a)
    r = a.request("DELETE", "/users/me", json={"password": "wrong-pass", "confirm_username": "leaver"})
    assert r.status_code == 403
    r = a.request("DELETE", "/users/me", json={"password": PASSWORD, "confirm_username": "LEAVER"})
    assert r.status_code == 422
    r = a.request("DELETE", "/users/me", json={"password": PASSWORD, "confirm_username": "leaver"})
    assert r.status_code == 200
    assert a.get("/auth/me").status_code == 401
    with app.state.db.session() as s:
        assert s.scalar(select(User)) is None
        assert s.scalar(select(PlayerProfile)) is None
    assert viewer.get("/leaderboard").json()["total"] == 0


def test_login_lockout_and_expiry(make_app, client_factory):
    app = make_app(lockout_threshold=5, lockout_seconds=900)
    c = client_factory(app)
    register(c, "locked", "locked@example.com")
    c.post("/auth/logout")
    for _ in range(5):
        assert c.post("/auth/login", json={"identifier": "locked", "password": "bad-password"}).status_code == 401
    r = c.post("/auth/login", json={"identifier": "locked", "password": PASSWORD})
    assert r.status_code == 429 and r.json()["code"] == "too_many_attempts"
    assert int(r.headers["Retry-After"]) > 0
    clock.advance(901)
    assert c.post("/auth/login", json={"identifier": "locked", "password": PASSWORD}).status_code == 200


def test_player_id_collision_retry(client_factory, monkeypatch):
    ids = iter(["IMP-000001", "IMP-000001", "IMP-000002"])
    monkeypatch.setattr(accounts, "new_player_id", lambda: next(ids))
    assert register(client_factory(), "one", "one@example.com")["player_id"] == "IMP-000001"
    assert register(client_factory(), "two", "two@example.com")["player_id"] == "IMP-000002"


def test_auth_required_errors_have_stable_shape(client):
    r = client.get("/auth/me")
    assert r.status_code == 401
    assert set(r.json()) == {"code", "message"}
    r = client.get("/does-not-exist")
    assert r.status_code == 404 and r.json()["code"] == "not_found"
