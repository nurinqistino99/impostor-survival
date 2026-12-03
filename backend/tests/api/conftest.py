from __future__ import annotations

from collections.abc import Callable, Iterator
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import clock
from app.config import Settings
from app.main import create_app

from .helpers import PASSWORD  # noqa: F401

FAST_LIMITS: dict[str, Any] = dict(
    login_per_minute=10_000,
    register_per_hour=10_000,
    accounts_per_ip_day=10_000,
    forgot_per_hour_ip=10_000,
    forgot_per_hour_email=10_000,
    guest_sessions_per_hour=10_000,
    game_actions_per_minute=10_000,
    guest_game_actions_per_minute=10_000,
    daily_games_user=10_000,
    daily_games_guest=10_000,
    guest_max_games=0,
)


class FakeHints:
    def __init__(self) -> None:
        self.value: Any = None
        self.fail = False
        self.calls = 0

    def __call__(self, word: str, category: str) -> str | None:
        self.calls += 1
        if self.fail:
            raise RuntimeError("model down")
        return self.value(word) if callable(self.value) else self.value


@pytest.fixture(autouse=True)
def _reset_clock() -> Iterator[None]:
    clock.reset()
    yield
    clock.reset()


@pytest.fixture
def db_url(tmp_path) -> str:
    return f"sqlite:///{(tmp_path / 'test.db').as_posix()}"


@pytest.fixture
def hints() -> FakeHints:
    return FakeHints()


@pytest.fixture
def make_settings(db_url) -> Callable[..., Settings]:
    def make(**overrides: Any) -> Settings:
        values: dict[str, Any] = dict(
            app_env="test",
            database_url=db_url,
            secret_key="test-secret-key-0123456789abcdef-0123456789",
            login_delay_base=0.0,
            session_hours=24 * 30,
            sabotage_probability=0.0,
            game_time_limit_seconds=0,
            cors_origins=["http://localhost:3000"],
            **FAST_LIMITS,
        )
        values.update(overrides)
        return Settings(**values)

    return make


@pytest.fixture
def make_app(make_settings, hints) -> Callable[..., FastAPI]:
    def make(**overrides: Any) -> FastAPI:
        return create_app(make_settings(**overrides), hint_provider=hints)

    return make


@pytest.fixture
def app(make_app) -> FastAPI:
    return make_app()


@pytest.fixture
def client_factory(app) -> Iterator[Callable[..., TestClient]]:
    clients: list[TestClient] = []

    def make(target: FastAPI | None = None) -> TestClient:
        c = TestClient(target or app)
        clients.append(c)
        return c

    yield make
    for c in clients:
        c.close()


@pytest.fixture
def client(client_factory) -> TestClient:
    return client_factory()