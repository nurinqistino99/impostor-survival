# PyInstaller spec for the installed game (one folder build).
# Run from the repository root:  pyinstaller installer/impostor.spec --noconfirm --distpath build/dist --workpath build/work
import os
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).resolve().parent
BACKEND = ROOT / "backend"
FRONTEND_DIST = ROOT / "frontend" / ".output" / "public"
sys.path.insert(0, str(BACKEND))

if not (FRONTEND_DIST / "index.html").is_file():
    raise SystemExit("Build the page first: cd frontend && npm run generate")

hiddenimports = (
    collect_submodules("app")
    + collect_submodules("uvicorn")
    + collect_submodules("alembic")
    + collect_submodules("sqlalchemy.dialects.sqlite")
    + ["argon2", "argon2._password_hasher", "email.mime.text", "dotenv"]
)

datas = [
    (str(BACKEND / "migrations"), "migrations"),
    (str(FRONTEND_DIST), "frontend_dist"),
]

a = Analysis(
    [str(ROOT / "installer" / "run_game.py")],
    pathex=[str(BACKEND)],
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=["pytest", "tests", "psycopg", "psycopg_binary", "redis", "tkinter"],
    noarchive=False,
)
pyz = PYZ(a.pure)
icon = str(ROOT / "installer" / "assets" / "icon.ico") if os.name == "nt" else None
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="ImpostorSurvival",
    console=True,
    icon=icon,
)
coll = COLLECT(exe, a.binaries, a.datas, name="ImpostorSurvival")
