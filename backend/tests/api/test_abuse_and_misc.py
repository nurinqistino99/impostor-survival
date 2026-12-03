from __future__ import annotations

import pytest
from alembic import command
from alembic.config import Config
from types import SimpleNamespace

from sqlalchemy import create_engine, inspect, text

from app import clock
from app.config import BACKEND_DIR
from app.models import Base

from .helpers import PASSWORD, guest, register, start


def _assert_429(r, code: str | None = None):
    assert r.status_code == 429, r.text
    assert int(r.headers["Retry-After"]) >= 1
    if code:
        assert r.json()["code"] == code


def test_login_rate_limit(make_app, client_factory):
    c = client_factory(make_app(login_per_minute=3))
    for _ in range(3):
        c.post("/auth/login", json={"identifier": "nobody", "password": "whatever1"})
    _assert_429(c.post("/auth/login", json={"identifier": "nobody", "password": "whatever1"}), "rate_limited")


def test_register_rate_limit(make_app, client_factory):
    app = make_app(register_per_hour=2)
    for i in range(2):
        register(client_factory(app), f"user{i}x", f"user{i}x@example.com")
    _assert_429(
        client_factory(app).post(
            "/auth/register",
            json={"username": "third", "email": "third@example.com", "password": PASSWORD, "confirm_password": PASSWORD},
        )
    )


def test_accounts_per_ip_per_day(make_app, client_factory):
    app = make_app(accounts_per_ip_day=1)
    register(client_factory(app), "only_one", "only_one@example.com")
    r = client_factory(app).post(
        "/auth/register",
        json={"username": "second", "email": "second@example.com", "password": PASSWORD, "confirm_password": PASSWORD},
    )
    _assert_429(r, "account_limit")


def test_forgot_password_limits(make_app, client_factory):
    c = client_factory(make_app(forgot_per_hour_email=2, forgot_per_hour_ip=4))
    for _ in range(2):
        assert c.post("/auth/forgot-password", json={"email": "a@example.com"}).status_code == 200
    _assert_429(c.post("/auth/forgot-password", json={"email": "a@example.com"}))
    assert c.post("/auth/forgot-password", json={"email": "b@example.com"}).status_code == 200
    _assert_429(c.post("/auth/forgot-password", json={"email": "c@example.com"}))


def test_guest_session_limit(make_app, client_factory):
    app = make_app(guest_sessions_per_hour=2)
    for _ in range(2):
        guest(client_factory(app))
    _assert_429(client_factory(app).post("/guest/session"))


def test_game_action_limit(make_app, client_factory):
    app = make_app(game_actions_per_minute=3)
    c = client_factory(app)
    register(c, "spammer", "spammer@example.com")
    gid = c.post("/games").json()["game"]["id"]
    c.post(f"/games/{gid}/guess-letter", json={"letter": "A"})
    c.post(f"/games/{gid}/guess-letter", json={"letter": "B"})
    _assert_429(c.post(f"/games/{gid}/guess-letter", json={"letter": "C"}))
    clock.advance(61)
    assert c.post(f"/games/{gid}/guess-letter", json={"letter": "C"}).status_code == 200


def test_daily_game_cap_counts_abandons_and_resets(make_app, client_factory):
    app = make_app(daily_games_user=2)
    c = client_factory(app)
    register(c, "capped", "capped@example.com")
    for _ in range(2):
        gid = c.post("/games").json()["game"]["id"]
        c.post(f"/games/{gid}/abandon")
    _assert_429(c.post("/games"), "daily_game_limit")
    clock.advance(86400)
    assert c.post("/games").status_code == 201


def test_guest_daily_cap(make_app, client_factory):
    app = make_app(daily_games_guest=1)
    c = client_factory(app)
    guest(c)
    gid = start(c)["id"]
    c.post(f"/games/{gid}/abandon")
    _assert_429(c.post("/games"), "daily_game_limit")


def test_origin_check(client):
    r = client.post("/guest/session", headers={"Origin": "https://evil.example"})
    assert r.status_code == 403 and r.json()["code"] == "bad_origin"
    r = client.post("/guest/session", headers={"Origin": "http://localhost:3000"})
    assert r.status_code == 201


def test_trusted_proxy_header(make_settings):
    from app.deps import client_ip

    def req(peer, xff, proxies):
        settings = make_settings(trusted_proxies=proxies)
        return SimpleNamespace(
            app=SimpleNamespace(state=SimpleNamespace(settings=settings)),
            client=SimpleNamespace(host=peer),
            headers={"x-forwarded-for": xff} if xff else {},
        )

    assert client_ip(req("10.0.0.5", "1.1.1.1", [])) == "10.0.0.5"
    assert client_ip(req("10.0.0.5", "1.1.1.1", ["10.0.0.0/8"])) == "1.1.1.1"
    assert client_ip(req("10.0.0.5", "6.6.6.6, 1.1.1.1, 10.0.0.9", ["10.0.0.0/8"])) == "1.1.1.1"
    assert client_ip(req("8.8.8.8", "1.1.1.1", ["10.0.0.0/8"])) == "8.8.8.8"


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok", "database": "ok"}


def test_docs_disabled_in_production(make_app, client_factory):
    app = make_app(app_env="production", email_mode="smtp", auto_create_tables=True)
    c = client_factory(app)
    assert c.get("/docs").status_code == 404
    assert c.get("/openapi.json").status_code == 404


def test_docs_available_in_dev(client):
    assert client.get("/docs").status_code == 200


def test_production_rejects_default_secret(make_settings):
    from app.config import DEV_SECRET
    from app.main import create_app

    with pytest.raises(RuntimeError):
        create_app(make_settings(app_env="production", email_mode="smtp", secret_key=DEV_SECRET))


def test_preferences_validation(client):
    register(client, "prefs", "prefs@example.com")
    r = client.patch("/users/me/preferences", json={"volume": 30, "sound": True, "reduce_motion": None})
    assert r.status_code == 200
    prefs = r.json()["user"]["preferences"]
    assert prefs["volume"] == 30 and prefs["sound"] is True and prefs["reduce_motion"] is None
    assert client.patch("/users/me/preferences", json={"volume": 300}).status_code == 422
    assert client.patch("/users/me/preferences", json={"language": "fr"}).status_code == 422
    assert client.patch("/users/me/preferences", json={"unknown": 1}).status_code == 422


def test_alembic_migration_matches_models(tmp_path):
    url = f"sqlite:///{(tmp_path / 'mig.db').as_posix()}"
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(cfg, "head")
    command.upgrade(cfg, "head")
    engine = create_engine(url)
    insp = inspect(engine)
    tables = set(insp.get_table_names()) - {"alembic_version"}
    assert tables == set(Base.metadata.tables)
    for name, table in Base.metadata.tables.items():
        cols = {c["name"] for c in insp.get_columns(name)}
        assert cols == {c.name for c in table.columns}, name
    with engine.connect() as conn:
        assert conn.execute(text("SELECT COUNT(*) FROM achievements")).scalar() == 9
    engine.dispose()
