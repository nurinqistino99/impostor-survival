"""Where the installed game keeps its data, and where bundled files live."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

APP_NAME = "ImpostorSurvival"
APP_SLUG = "impostor-survival"
BACKEND_DIR = Path(__file__).resolve().parent.parent


def data_dir() -> Path:
    """Player data folder (outside the install folder).

    Windows: %APPDATA%\\ImpostorSurvival   Linux: ~/.config/impostor-survival
    IMPOSTOR_DATA_DIR overrides it (tests, portable runs).
    """
    override = os.environ.get("IMPOSTOR_DATA_DIR")
    if override:
        return Path(override)
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / APP_NAME
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / APP_SLUG


def settings_file() -> Path:
    return data_dir() / "settings.json"


def bundle_dir() -> Path:
    """Folder with bundled files: the PyInstaller temp dir, or the backend folder from source."""
    return Path(getattr(sys, "_MEIPASS", BACKEND_DIR))


def frontend_dist() -> Path | None:
    """The built Nuxt page (nuxt generate). None if it is not available."""
    candidates = []
    if os.environ.get("FRONTEND_DIST"):
        candidates.append(Path(os.environ["FRONTEND_DIST"]))
    candidates += [bundle_dir() / "frontend_dist", BACKEND_DIR.parent / "frontend" / ".output" / "public"]
    for path in candidates:
        if (path / "index.html").is_file():
            return path
    return None


def read_settings_file() -> dict[str, Any]:
    path = settings_file()
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def write_settings_file(values: dict[str, Any]) -> Path:
    """Write settings.json readable by the owner only. Never logs the values."""
    path = settings_file()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    payload = json.dumps(values, indent=2, sort_keys=True)
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(payload)
    os.replace(tmp, path)
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass
    return path
