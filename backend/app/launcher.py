"""Installed-game launcher: python -m app.launcher (or the bundled ImpostorSurvival.exe).

Starts the game on 127.0.0.1 (a free port if 8401 is busy), prepares the player's data
folder and database, opens the browser, and stops when this window is closed.
"""
from __future__ import annotations

import os
import secrets
import socket
import sys
import threading
import time
import webbrowser

PREFERRED_PORT = 8401


def pick_port(preferred: int = PREFERRED_PORT) -> int:
    for port in (preferred, *range(preferred + 1, preferred + 20)):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def ensure_secret_key() -> None:
    from . import paths

    values = paths.read_settings_file()
    if not values.get("SECRET_KEY"):
        values["SECRET_KEY"] = secrets.token_urlsafe(48)
        paths.write_settings_file(values)


def run_migrations(database_url: str) -> None:
    from alembic import command
    from alembic.config import Config

    from . import paths

    cfg = Config()
    cfg.set_main_option("script_location", str(paths.bundle_dir() / "migrations"))
    cfg.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))
    command.upgrade(cfg, "head")


def open_browser_when_ready(url: str, port: int) -> None:
    def wait_and_open() -> None:
        for _ in range(100):
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.5):
                    break
            except OSError:
                time.sleep(0.2)
        webbrowser.open(url)

    threading.Thread(target=wait_and_open, daemon=True).start()


def main() -> int:
    os.environ.setdefault("APP_MODE", "desktop")
    os.environ.setdefault("IMPOSTOR_NO_DOTENV", "1")
    port = pick_port(int(os.environ.get("PORT", PREFERRED_PORT)))
    base = f"http://127.0.0.1:{port}"
    os.environ["CORS_ORIGINS"] = f"{base},http://localhost:{port}"
    os.environ["FRONTEND_URL"] = base

    from . import paths

    paths.data_dir().mkdir(parents=True, exist_ok=True)
    ensure_secret_key()

    from .config import Settings

    settings = Settings.from_env()
    print("=" * 60)
    print("  IMPOSTOR SURVIVAL  -  Guess the word. Escape the airlock.")
    print("=" * 60)
    print(f"  Game address : {base}")
    print(f"  Your data    : {paths.data_dir()}")
    print("  Close this window to stop the game.")
    print("=" * 60, flush=True)

    try:
        run_migrations(settings.database_url)
    except Exception as exc:  # pragma: no cover - shown to the player
        print(f"Could not prepare the game database: {type(exc).__name__}: {exc}")
        input("Press Enter to close...")
        return 1

    import uvicorn

    from .main import create_app

    app = create_app(settings)
    open_browser_when_ready(base, port)
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning", access_log=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
