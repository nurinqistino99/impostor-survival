from __future__ import annotations

import json
import socket
from types import SimpleNamespace

import pytest
from sqlalchemy import text, update
from sqlalchemy.exc import DBAPIError

from app import paths
from app.api import setup as setup_api
from app.config import Settings
from app.errors import ApiError
from app.models import PlayerProfile

from .helpers import register

FAKE_KEY = "test-openai-key-ABCD"


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    folder = tmp_path / "player-data"
    monkeypatch.setenv("IMPOSTOR_DATA_DIR", str(folder))
    return folder


@pytest.fixture
def good_key(monkeypatch):
    monkeypatch.setattr(setup_api.hints_mod, "verify_openai_key", lambda key, base="": (key == FAKE_KEY, None if key == FAKE_KEY else "key_rejected"))


def desktop(make_app, client_factory, **over):
    app = make_app(app_mode="desktop", email_mode="off", llm_api_key="", **over)
    return app, client_factory(app)


def test_status_requires_setup_when_no_key(make_app, client_factory, data_dir):
    app, c = desktop(make_app, client_factory)
    st = c.get("/setup/status").json()
    assert st["desktop"] is True and st["setup_required"] is True and st["has_key"] is False
    assert st["reset_enabled"] is False


def test_test_key_endpoint(make_app, client_factory, data_dir, good_key):
    app, c = desktop(make_app, client_factory)
    assert c.post("/setup/test-key", json={"api_key": FAKE_KEY}).json() == {"ok": True, "code": None}
    assert c.post("/setup/test-key", json={"api_key": "wrong"}).json()["code"] == "key_rejected"


def test_save_writes_settings_file_and_never_returns_key(make_app, client_factory, data_dir, good_key):
    app, c = desktop(make_app, client_factory)
    bad = c.post("/setup/save", json={"api_key": "wrong", "skip_email": True})
    assert bad.status_code == 422 and bad.json()["code"] == "key_rejected"
    r = c.post("/setup/save", json={"api_key": FAKE_KEY, "model": "gpt-4o-mini", "skip_email": True})
    assert r.status_code == 200
    assert FAKE_KEY not in r.text
    assert r.json()["key_hint"] == "••••ABCD" and r.json()["setup_required"] is False
    saved = json.loads((data_dir / "settings.json").read_text())
    assert saved["LLM_API_KEY"] == FAKE_KEY and saved["EMAIL_MODE"] == "off" and saved["SECRET_KEY"]
    assert app.state.settings.llm_api_key == FAKE_KEY
    assert FAKE_KEY not in c.get("/setup/status").text


def test_skip_email_turns_reset_off(make_app, client_factory, data_dir, good_key):
    app, c = desktop(make_app, client_factory)
    c.post("/setup/save", json={"api_key": FAKE_KEY, "skip_email": True})
    assert c.get("/meta").json()["reset_enabled"] is False
    r = c.post("/auth/forgot-password", json={"email": "someone@example.com"})
    assert r.status_code == 409 and r.json()["code"] == "reset_disabled"


def test_email_settings_guess_server_and_enable_reset(make_app, client_factory, data_dir, good_key, monkeypatch):
    sent = []
    monkeypatch.setattr(setup_api.emailer_mod, "send_test_email", lambda *a, **k: sent.append(a))
    app, c = desktop(make_app, client_factory)
    t = c.post("/setup/test-email", json={"email": "player@gmail.com", "app_password": "abcd efgh"}).json()
    assert t["ok"] is True and t["smtp_host"] == "smtp.gmail.com" and sent
    unknown = c.post("/setup/test-email", json={"email": "me@my-own-domain.dev", "app_password": "x"})
    assert unknown.status_code == 422 and unknown.json()["code"] == "smtp_unknown"
    r = c.post("/setup/save", json={"api_key": FAKE_KEY, "email": "player@gmail.com", "app_password": "abcd efgh"})
    assert r.json()["reset_enabled"] is True and r.json()["email"] == "player@gmail.com"
    assert "abcd efgh" not in r.text
    saved = json.loads((data_dir / "settings.json").read_text())
    assert saved["SMTP_HOST"] == "smtp.gmail.com" and saved["EMAIL_MODE"] == "smtp"


def test_setup_is_local_only():
    def req(host, app_env="development", mode="desktop"):
        st = Settings(app_env=app_env, app_mode=mode)
        return SimpleNamespace(client=SimpleNamespace(host=host), app=SimpleNamespace(state=SimpleNamespace(settings=st)))

    setup_api.require_local(req("127.0.0.1"))
    with pytest.raises(ApiError) as err:
        setup_api.require_local(req("192.168.1.20"))
    assert err.value.code == "local_only"
    with pytest.raises(ApiError) as err:
        setup_api.require_setup_allowed(req("127.0.0.1", mode="server"))
    assert err.value.status == 404


def test_settings_loader_env_then_file(tmp_path, monkeypatch):
    monkeypatch.setenv("IMPOSTOR_DATA_DIR", str(tmp_path))
    for name in ("LLM_API_KEY", "OPENAI_API_KEY", "LLM_MODEL", "OPENAI_MODEL", "APP_MODE", "DATABASE_URL", "SMTP_HOST", "EMAIL_MODE", "APP_ENV"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr("app.config.load_dotenv", lambda *a, **k: None)
    paths.write_settings_file({"LLM_API_KEY": "file-key", "LLM_MODEL": "file-model"})
    monkeypatch.setenv("APP_MODE", "desktop")
    s = Settings.from_env()
    assert (s.llm_api_key, s.llm_model, s.api_prefix, s.email_mode) == ("file-key", "file-model", "/api", "off")
    assert s.database_url == f"sqlite:///{(tmp_path / 'impostor.db').as_posix()}"
    monkeypatch.setenv("LLM_API_KEY", "env-key")
    assert Settings.from_env().llm_api_key == "env-key"


def test_built_page_served_with_api_prefix(make_app, client_factory, tmp_path, monkeypatch):
    dist = tmp_path / "dist"
    (dist / "_nuxt").mkdir(parents=True)
    (dist / "index.html").write_text("<html>IMPOSTOR PAGE</html>")
    (dist / "_nuxt" / "app.js").write_text("console.log(1)")
    monkeypatch.setenv("FRONTEND_DIST", str(dist))
    app = make_app(serve_frontend=True, api_prefix="/api")
    c = client_factory(app)
    assert c.get("/api/health").json()["status"] == "ok"
    assert "IMPOSTOR PAGE" in c.get("/lobby").text
    assert "IMPOSTOR PAGE" in c.get("/game/some-id").text
    assert c.get("/_nuxt/app.js").text == "console.log(1)"
    assert c.get("/api/does-not-exist").status_code == 404
    assert c.get("/health").status_code == 200 and "IMPOSTOR PAGE" in c.get("/health").text


def test_player_id_trigger_blocks_changes(client, app):
    user = register(client, "fixed_id", "fixed_id@example.com")
    with app.state.db.session() as s:
        with pytest.raises(DBAPIError):
            s.execute(update(PlayerProfile).where(PlayerProfile.player_id == user["player_id"]).values(player_id="IMP-999999"))
            s.commit()


def test_launcher_picks_free_port():
    from app.launcher import pick_port

    with socket.socket() as busy:
        busy.bind(("127.0.0.1", 0))
        taken = busy.getsockname()[1]
        assert pick_port(taken) != taken


def test_alembic_head_has_trigger(tmp_path):
    from alembic import command
    from alembic.config import Config
    from sqlalchemy import create_engine

    from app.config import BACKEND_DIR

    url = f"sqlite:///{(tmp_path / 'trig.db').as_posix()}"
    cfg = Config()
    cfg.set_main_option("script_location", str(BACKEND_DIR / "migrations"))
    cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(cfg, "head")
    engine = create_engine(url)
    with engine.connect() as conn:
        names = conn.execute(text("SELECT name FROM sqlite_master WHERE type='trigger'")).scalars().all()
    engine.dispose()
    assert "trg_player_id_permanent" in names
