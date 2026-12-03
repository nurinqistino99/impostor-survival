"""Create the PostgreSQL database named in DATABASE_URL (backend/.env), then run Alembic.

Usage (from the backend folder):
    python scripts/create_db.py

Safe to run again: it skips the database if it already exists, and
`alembic upgrade head` only applies missing migrations.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND))

import psycopg  # noqa: E402
from psycopg import sql  # noqa: E402
from sqlalchemy.engine import make_url  # noqa: E402

from app.config import Settings  # noqa: E402


def main() -> int:
    settings = Settings.from_env()
    url = make_url(settings.database_url)
    if not url.drivername.startswith("postgresql"):
        print(f"DATABASE_URL is not PostgreSQL ({url.drivername}). Nothing to create.")
        return 1
    name = url.database
    if not name:
        print("DATABASE_URL has no database name.")
        return 1

    conninfo = {
        "host": url.host or "127.0.0.1",
        "port": url.port or 5432,
        "user": url.username or "postgres",
        "dbname": "postgres",
    }
    if url.password:
        conninfo["password"] = url.password

    print(f"Connecting to PostgreSQL at {conninfo['host']}:{conninfo['port']} as {conninfo['user']} ...")
    try:
        with psycopg.connect(**conninfo, autocommit=True) as conn:
            exists = conn.execute("SELECT 1 FROM pg_database WHERE datname = %s", (name,)).fetchone()
            if exists:
                print(f"Database '{name}' already exists. Skipping CREATE.")
            else:
                conn.execute(sql.SQL("CREATE DATABASE {} ENCODING 'UTF8'").format(sql.Identifier(name)))
                print(f"Database '{name}' created.")
    except psycopg.OperationalError as exc:
        print("Could not connect to PostgreSQL. Check that it is running and that the user and password")
        print("in DATABASE_URL are correct.")
        print(f"Details: {exc.__class__.__name__}")
        return 1

    print("Creating tables with Alembic (alembic upgrade head) ...")
    result = subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=BACKEND)
    if result.returncode != 0:
        print("Alembic failed. See the messages above.")
        return result.returncode
    print(f"Done. Database '{name}' is ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
