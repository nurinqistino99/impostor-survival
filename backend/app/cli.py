"""Maintenance commands: python -m app.cli cleanup | init-db"""
from __future__ import annotations

import sys

from .config import Settings
from .db import Database
from .ratelimit import RateLimiter
from .services.accounts import purge_expired_guests


def main(argv: list[str]) -> int:
    settings = Settings.from_env()
    db = Database(settings.database_url)
    command = argv[1] if len(argv) > 1 else ""
    if command == "cleanup":
        with db.session() as s:
            removed = purge_expired_guests(s)
            s.commit()
        RateLimiter(db, settings.redis_url).purge_expired()
        print(f"Removed {removed} expired guest sessions.")
        return 0
    if command == "init-db":
        db.create_all()
        print("Tables created (development only; use 'alembic upgrade head' in production).")
        return 0
    print("Usage: python -m app.cli [cleanup|init-db]")
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
