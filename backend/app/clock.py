from __future__ import annotations

import time as _time
from datetime import datetime, timedelta, timezone

_offset = timedelta(0)


def utcnow() -> datetime:
    """Naive UTC 'now'. Stored the same way in SQLite and Postgres."""
    return datetime.now(timezone.utc).replace(tzinfo=None) + _offset


def timestamp() -> float:
    return _time.time() + _offset.total_seconds()


def advance(seconds: float) -> None:
    global _offset
    _offset += timedelta(seconds=seconds)


def reset() -> None:
    global _offset
    _offset = timedelta(0)
