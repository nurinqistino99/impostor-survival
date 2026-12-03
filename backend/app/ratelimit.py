"""Fixed-window rate limiting. Redis when REDIS_URL is set, else a DB table."""
from __future__ import annotations

import logging
import math
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from sqlalchemy import delete, update
from sqlalchemy.exc import IntegrityError

from . import clock
from .db import Database
from .errors import ApiError
from .models import RateLimitCounter

log = logging.getLogger("impostor.ratelimit")


@dataclass
class Window:
    key: str
    retry_after: int


class RateLimiter:
    def __init__(self, db: Database, redis_url: str | None = None) -> None:
        self.db = db
        self.redis: Any = None
        if redis_url:
            import redis

            self.redis = redis.Redis.from_url(redis_url)

    @staticmethod
    def _window(key: str, seconds: int) -> Window:
        now = clock.timestamp()
        bucket = int(now // seconds)
        retry_after = max(1, math.ceil(seconds - (now % seconds)))
        return Window(f"rl:{key}:{seconds}:{bucket}", retry_after)

    def peek(self, key: str, seconds: int) -> tuple[int, int]:
        w = self._window(key, seconds)
        if self.redis is not None:
            value = self.redis.get(w.key)
            return int(value or 0), w.retry_after
        with self.db.session() as s:
            row = s.get(RateLimitCounter, w.key)
            return (row.count if row else 0), w.retry_after

    def increment(self, key: str, seconds: int) -> tuple[int, int]:
        w = self._window(key, seconds)
        if self.redis is not None:
            pipe = self.redis.pipeline()
            pipe.incr(w.key)
            pipe.expire(w.key, seconds + 5)
            count = int(pipe.execute()[0])
            return count, w.retry_after
        expires = clock.utcnow() + timedelta(seconds=w.retry_after + 5)
        for _ in range(3):
            with self.db.session() as s:
                try:
                    updated = s.execute(
                        update(RateLimitCounter)
                        .where(RateLimitCounter.key == w.key)
                        .values(count=RateLimitCounter.count + 1)
                    )
                    if updated.rowcount == 0:  # type: ignore[attr-defined]
                        s.add(RateLimitCounter(key=w.key, count=1, expires_at=expires))
                    s.commit()
                    row = s.get(RateLimitCounter, w.key)
                    return (row.count if row else 1), w.retry_after
                except IntegrityError:
                    s.rollback()
        return 1, w.retry_after

    def hit(self, key: str, limit: int, seconds: int, code: str = "rate_limited") -> None:
        """Count one request and raise 429 when the limit is passed."""
        count, retry_after = self.increment(key, seconds)
        if count > limit:
            raise ApiError(
                429,
                code,
                "Too many requests. Please wait and try again.",
                {"Retry-After": str(retry_after)},
            )

    def check(self, key: str, limit: int, seconds: int, code: str = "rate_limited") -> None:
        """Raise 429 if the limit is already reached, without counting."""
        count, retry_after = self.peek(key, seconds)
        if count >= limit:
            raise ApiError(
                429,
                code,
                "Too many attempts. Please wait and try again.",
                {"Retry-After": str(retry_after)},
            )

    def reset(self, key: str, seconds: int) -> None:
        w = self._window(key, seconds)
        if self.redis is not None:
            self.redis.delete(w.key)
            return
        with self.db.session() as s:
            s.execute(delete(RateLimitCounter).where(RateLimitCounter.key == w.key))
            s.commit()

    def purge_expired(self) -> None:
        if self.redis is not None:
            return
        with self.db.session() as s:
            s.execute(delete(RateLimitCounter).where(RateLimitCounter.expires_at < clock.utcnow()))
            s.commit()

