from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

from . import paths

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEV_SECRET = "dev-insecure-secret-change-me"

# Names a player's settings.json may contain (same names as .env.example).
SETTINGS_FILE_KEYS = (
    "LLM_PROVIDER", "LLM_API_KEY", "LLM_MODEL", "LLM_BASE_URL",
    "EMAIL_MODE", "SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM", "SMTP_STARTTLS",
    "SECRET_KEY", "GAME_TIME_LIMIT_SECONDS", "SABOTAGE_PROBABILITY", "GUEST_MAX_GAMES",
)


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
    app_mode: str = "server"
    api_prefix: str = ""
    serve_frontend: bool = False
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
    openai_price_input_per_m: float = 0.0
    openai_price_output_per_m: float = 0.0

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
    def is_desktop(self) -> bool:
        return self.app_mode == "desktop"

    @property
    def docs_enabled(self) -> bool:
        return self.app_env in ("development", "test")

    @property
    def reset_enabled(self) -> bool:
        """Forgot-password works only when mail can actually be delivered (or printed in dev)."""
        if self.email_mode == "dev":
            return True
        return self.email_mode == "smtp" and bool(self.smtp_host)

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
        """One loader for everyone: environment variables first (developers),
        then the player's settings.json (installed game), then defaults."""
        if not os.environ.get("IMPOSTOR_NO_DOTENV"):
            load_dotenv(BACKEND_DIR / ".env")
        file_values = {k: str(v) for k, v in paths.read_settings_file().items() if k in SETTINGS_FILE_KEYS}

        def e(name: str, default: str | None = None) -> str | None:
            value = os.environ.get(name)
            if value is not None and value != "":
                return value
            if name in file_values and file_values[name] != "":
                return file_values[name]
            return default

        d = cls()
        app_mode = e("APP_MODE", "server") or "server"
        desktop = app_mode == "desktop"
        app_env = e("APP_ENV", "desktop" if desktop else d.app_env) or d.app_env
        default_db = f"sqlite:///{(paths.data_dir() / 'impostor.db').as_posix()}" if desktop else d.database_url
        smtp_host = e("SMTP_HOST", "") or ""
        default_email_mode = ("smtp" if smtp_host else "off") if desktop else d.email_mode
        return cls(
            app_env=app_env,
            app_mode=app_mode,
            api_prefix=e("API_PREFIX", "/api" if desktop else "") or "",
            serve_frontend=_bool(e("SERVE_FRONTEND"), desktop),
            database_url=e("DATABASE_URL", default_db) or default_db,
            secret_key=e("SECRET_KEY", d.secret_key) or d.secret_key,
            auto_create_tables=_bool(e("AUTO_CREATE_TABLES"), app_env not in ("production", "desktop")),
            session_hours=_int(e("SESSION_HOURS"), d.session_hours),
            remember_days=_int(e("SESSION_REMEMBER_DAYS"), d.remember_days),
            guest_hours=_int(e("GUEST_SESSION_HOURS"), d.guest_hours),
            cookie_domain=e("COOKIE_DOMAIN") or None,
            cors_origins=_list(e("CORS_ORIGINS"), d.cors_origins),
            trusted_proxies=_list(e("TRUSTED_PROXIES"), []),
            redis_url=e("REDIS_URL") or None,
            frontend_url=(e("FRONTEND_URL", d.frontend_url) or d.frontend_url).rstrip("/"),
            email_mode=e("EMAIL_MODE", default_email_mode) or default_email_mode,
            smtp_host=smtp_host,
            smtp_port=_int(e("SMTP_PORT"), d.smtp_port),
            smtp_user=e("SMTP_USER", "") or "",
            smtp_password=e("SMTP_PASSWORD", "") or "",
            smtp_from=e("SMTP_FROM", d.smtp_from) or d.smtp_from,
            smtp_starttls=_bool(e("SMTP_STARTTLS"), True),
            turnstile_enabled=_bool(e("TURNSTILE_ENABLED"), False),
            turnstile_secret=e("TURNSTILE_SECRET_KEY", "") or "",
            llm_provider=e("LLM_PROVIDER", d.llm_provider) or d.llm_provider,
            llm_api_key=e("LLM_API_KEY") or e("OPENAI_API_KEY", "") or "",
            llm_model=e("LLM_MODEL") or e("OPENAI_MODEL", d.llm_model) or d.llm_model,
            llm_base_url=e("LLM_BASE_URL", "") or "",
            llm_timeout=_float(e("LLM_TIMEOUT"), d.llm_timeout),
            sabotage_probability=_float(e("SABOTAGE_PROBABILITY"), d.sabotage_probability),
            game_time_limit_seconds=_int(e("GAME_TIME_LIMIT_SECONDS"), d.game_time_limit_seconds),
            daily_games_user=_int(e("DAILY_GAMES_USER"), d.daily_games_user),
            daily_games_guest=_int(e("DAILY_GAMES_GUEST"), d.daily_games_guest),
            guest_max_games=_int(e("GUEST_MAX_GAMES"), d.guest_max_games),
            accounts_per_ip_day=_int(e("ACCOUNTS_PER_IP_DAY"), d.accounts_per_ip_day),
            login_delay_base=_float(e("LOGIN_DELAY_BASE"), d.login_delay_base),
            openai_price_input_per_m=_float(e("OPENAI_PRICE_INPUT_PER_M"), 0.0),
            openai_price_output_per_m=_float(e("OPENAI_PRICE_OUTPUT_PER_M"), 0.0),
        )
