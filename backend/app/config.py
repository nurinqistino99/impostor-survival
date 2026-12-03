from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEV_SECRET = "dev-insecure-secret-change-me"


def _list(value: str | None, default: list[str]) -> list[str]:
    if value is None or not value.strip():
        return list(default)
    return [item.strip() for item in value.split(",") if item.strip()]


def _bool(value: str | None, default: bool) -> bool:
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _int(value: str | None, default: int) -> int:
    return int(value) if value not in (None, "") else default


def _float(value: str | None, default: float) -> float:
    return float(value) if value not in (None, "") else default


@dataclass
class Settings:
    app_env: str = "development"
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'impostor.db').as_posix()}"
    secret_key: str = DEV_SECRET
    auto_create_tables: bool = True

    session_cookie: str = "imp_session"
    guest_cookie: str = "imp_guest"
    session_hours: int = 24
    remember_days: int = 30
    guest_hours: int = 24
    cookie_domain: str | None = None

    cors_origins: list[str] = field(default_factory=lambda: ["http://localhost:3000", "http://127.0.0.1:3000"])
    trusted_proxies: list[str] = field(default_factory=list)
    redis_url: str | None = None

    frontend_url: str = "http://localhost:3000"
    email_mode: str = "dev"
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = "Impostor Survival <no-reply@example.com>"
    smtp_starttls: bool = True

    turnstile_enabled: bool = False
    turnstile_secret: str = ""

    llm_provider: str = "openai"
    llm_api_key: str = ""
    llm_model: str = "gpt-4o-mini"
    llm_base_url: str = ""
    llm_timeout: float = 8.0

    sabotage_probability: float = 0.4
    game_time_limit_seconds: int = 180

    daily_games_user: int = 100
    daily_games_guest: int = 20
    guest_max_games: int = 1
    accounts_per_ip_day: int = 3
    login_per_minute: int = 10
    register_per_hour: int = 5
    forgot_per_hour_ip: int = 5
    forgot_per_hour_email: int = 3
    guest_sessions_per_hour: int = 10
    game_actions_per_minute: int = 60
    guest_game_actions_per_minute: int = 30
    lockout_threshold: int = 5
    lockout_seconds: int = 900
    login_delay_base: float = 0.25
    login_delay_max: float = 2.0

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def cookie_secure(self) -> bool:
        return self.is_production

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    def validate(self) -> None:
        if self.is_production:
            if self.secret_key == DEV_SECRET or len(self.secret_key) < 32:
                raise RuntimeError("SECRET_KEY must be set to a long random value in production.")
            if self.email_mode != "smtp":
                raise RuntimeError("EMAIL_MODE must be smtp in production.")
        if self.game_time_limit_seconds < 0:
            raise RuntimeError("GAME_TIME_LIMIT_SECONDS must be 0 (off) or more.")
        if not 0 <= self.sabotage_probability <= 1:
            raise RuntimeError("SABOTAGE_PROBABILITY must be between 0 and 1.")

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv(BACKEND_DIR / ".env")
        e = os.environ.get
        d = cls()
        app_env = e("APP_ENV", d.app_env)
        return cls(
            app_env=app_env,
            database_url=e("DATABASE_URL", d.database_url),
            secret_key=e("SECRET_KEY", d.secret_key),
            auto_create_tables=_bool(e("AUTO_CREATE_TABLES"), app_env != "production"),
            session_hours=_int(e("SESSION_HOURS"), d.session_hours),
            remember_days=_int(e("SESSION_REMEMBER_DAYS"), d.remember_days),
            guest_hours=_int(e("GUEST_SESSION_HOURS"), d.guest_hours),
            cookie_domain=e("COOKIE_DOMAIN") or None,
            cors_origins=_list(e("CORS_ORIGINS"), d.cors_origins),
            trusted_proxies=_list(e("TRUSTED_PROXIES"), []),
            redis_url=e("REDIS_URL") or None,
            frontend_url=e("FRONTEND_URL", d.frontend_url).rstrip("/"),
            email_mode=e("EMAIL_MODE", d.email_mode),
            smtp_host=e("SMTP_HOST", ""),
            smtp_port=_int(e("SMTP_PORT"), d.smtp_port),
            smtp_user=e("SMTP_USER", ""),
            smtp_password=e("SMTP_PASSWORD", ""),
            smtp_from=e("SMTP_FROM", d.smtp_from),
            smtp_starttls=_bool(e("SMTP_STARTTLS"), True),
            turnstile_enabled=_bool(e("TURNSTILE_ENABLED"), False),
            turnstile_secret=e("TURNSTILE_SECRET_KEY", ""),
            llm_provider=e("LLM_PROVIDER", d.llm_provider),
            llm_api_key=e("LLM_API_KEY", ""),
            llm_model=e("LLM_MODEL", d.llm_model),
            llm_base_url=e("LLM_BASE_URL", ""),
            llm_timeout=_float(e("LLM_TIMEOUT"), d.llm_timeout),
            sabotage_probability=_float(e("SABOTAGE_PROBABILITY"), d.sabotage_probability),
            game_time_limit_seconds=_int(e("GAME_TIME_LIMIT_SECONDS"), d.game_time_limit_seconds),
            daily_games_user=_int(e("DAILY_GAMES_USER"), d.daily_games_user),
            daily_games_guest=_int(e("DAILY_GAMES_GUEST"), d.daily_games_guest),
            guest_max_games=_int(e("GUEST_MAX_GAMES"), d.guest_max_games),
            accounts_per_ip_day=_int(e("ACCOUNTS_PER_IP_DAY"), d.accounts_per_ip_day),
            login_delay_base=_float(e("LOGIN_DELAY_BASE"), d.login_delay_base),
        )