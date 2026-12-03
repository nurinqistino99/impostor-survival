"""First-run setup for the installed game: OpenAI key and optional email.

Local only. Writes only the player's settings.json. Never returns the key.
"""
from __future__ import annotations

import secrets
import smtplib

from fastapi import APIRouter, Depends, Request
from pydantic import Field

from .. import emailer as emailer_mod
from .. import hints as hints_mod
from .. import paths
from ..config import DEV_SECRET, Settings
from ..constants import EMAIL_RE
from ..deps import get_settings
from ..emailer import Mailer
from ..errors import ApiError
from .schemas import Body

router = APIRouter(prefix="/setup", tags=["setup"])

LOCAL_HOSTS = {"127.0.0.1", "::1", "localhost"}


def require_local(request: Request) -> None:
    settings: Settings = request.app.state.settings
    host = request.client.host if request.client else ""
    allowed = set(LOCAL_HOSTS)
    if settings.app_env == "test":
        allowed.add("testclient")
    if host not in allowed:
        raise ApiError(403, "local_only", "Setup is only available on this computer.")


def require_setup_allowed(request: Request) -> None:
    require_local(request)
    settings: Settings = request.app.state.settings
    if not (settings.is_desktop or settings.app_env == "test"):
        raise ApiError(404, "not_found", "Not found.")


def mask(key: str) -> str | None:
    key = (key or "").strip()
    return f"••••{key[-4:]}" if len(key) >= 4 else None


def status_payload(request: Request) -> dict:
    st: Settings = request.app.state.settings
    provider = request.app.state.hint_provider
    last = getattr(provider, "last_error", None)
    return {
        "desktop": st.is_desktop,
        "setup_required": st.is_desktop and not st.llm_api_key,
        "has_key": bool(st.llm_api_key),
        "key_hint": mask(st.llm_api_key),
        "key_status": last if last in ("key_rejected", "key_no_credit") else ("ok" if st.llm_api_key else "missing"),
        "model": st.llm_model,
        "email": st.smtp_user or None,
        "smtp_host": st.smtp_host or None,
        "smtp_port": st.smtp_port if st.smtp_host else None,
        "reset_enabled": st.reset_enabled,
    }


class KeyIn(Body):
    api_key: str | None = Field(default=None, max_length=300)
    model: str | None = Field(default=None, max_length=100)


class EmailIn(Body):
    email: str = Field(max_length=254)
    app_password: str = Field(max_length=200)
    smtp_host: str | None = Field(default=None, max_length=200)
    smtp_port: int | None = Field(default=None, ge=1, le=65535)


class SaveIn(Body):
    api_key: str | None = Field(default=None, max_length=300)
    model: str | None = Field(default=None, max_length=100)
    skip_email: bool = False
    email: str | None = Field(default=None, max_length=254)
    app_password: str | None = Field(default=None, max_length=200)
    smtp_host: str | None = Field(default=None, max_length=200)
    smtp_port: int | None = Field(default=None, ge=1, le=65535)


def _resolve_smtp(email: str, host: str | None, port: int | None) -> tuple[str, int]:
    if not EMAIL_RE.match(email.strip()):
        raise ApiError(422, "invalid_email", "Enter a valid email address.")
    if host:
        return host.strip(), port or 587
    guessed = emailer_mod.guess_smtp(email)
    if guessed is None:
        raise ApiError(422, "smtp_unknown", "Enter the mail server and port for this provider.")
    return guessed[0], port or guessed[1]


@router.get("/status")
def status(request: Request, _: None = Depends(require_local)) -> dict:
    return status_payload(request)


@router.post("/test-key")
def test_key(body: KeyIn, request: Request, settings: Settings = Depends(get_settings), _: None = Depends(require_setup_allowed)) -> dict:
    key = (body.api_key or "").strip() or settings.llm_api_key
    ok, code = hints_mod.verify_openai_key(key, settings.llm_base_url)
    return {"ok": ok, "code": code}


@router.post("/test-email")
def test_email(body: EmailIn, _: None = Depends(require_setup_allowed)) -> dict:
    host, port = _resolve_smtp(body.email, body.smtp_host, body.smtp_port)
    try:
        emailer_mod.send_test_email(host, port, body.email.strip(), body.app_password)
    except smtplib.SMTPAuthenticationError:
        return {"ok": False, "code": "email_auth_failed", "smtp_host": host, "smtp_port": port}
    except Exception:
        return {"ok": False, "code": "email_failed", "smtp_host": host, "smtp_port": port}
    return {"ok": True, "code": None, "smtp_host": host, "smtp_port": port}


@router.post("/save")
def save(body: SaveIn, request: Request, settings: Settings = Depends(get_settings), _: None = Depends(require_setup_allowed)) -> dict:
    new_key = (body.api_key or "").strip()
    key = new_key or settings.llm_api_key
    if not key:
        raise ApiError(422, "key_missing", "Enter your OpenAI API key.")
    if new_key:
        ok, code = hints_mod.verify_openai_key(new_key, settings.llm_base_url)
        if not ok:
            raise ApiError(422, code or "key_rejected", "The OpenAI key did not pass the test.")

    values = paths.read_settings_file()
    values["LLM_PROVIDER"] = "openai"
    values["LLM_API_KEY"] = key
    values["LLM_MODEL"] = (body.model or "").strip() or values.get("LLM_MODEL") or settings.llm_model
    if not values.get("SECRET_KEY"):
        values["SECRET_KEY"] = settings.secret_key if settings.secret_key != DEV_SECRET else secrets.token_urlsafe(48)

    if body.skip_email:
        for k in ("SMTP_HOST", "SMTP_PORT", "SMTP_USER", "SMTP_PASSWORD", "SMTP_FROM"):
            values.pop(k, None)
        values["EMAIL_MODE"] = "off"
    elif body.email:
        email = body.email.strip()
        password = body.app_password or (values.get("SMTP_PASSWORD") if values.get("SMTP_USER") == email else None)
        if not password:
            raise ApiError(422, "app_password_missing", "Enter the email app password.")
        host, port = _resolve_smtp(email, body.smtp_host, body.smtp_port)
        values.update(
            {
                "EMAIL_MODE": "smtp",
                "SMTP_HOST": host,
                "SMTP_PORT": str(port),
                "SMTP_USER": email,
                "SMTP_PASSWORD": password,
                "SMTP_FROM": f"Impostor Survival <{email}>",
                "SMTP_STARTTLS": "true",
            }
        )
    paths.write_settings_file(values)

    # apply to the running game without a restart
    settings.llm_provider = "openai"
    settings.llm_api_key = key
    settings.llm_model = values["LLM_MODEL"]
    settings.email_mode = values.get("EMAIL_MODE", settings.email_mode)
    settings.smtp_host = values.get("SMTP_HOST", "") if settings.email_mode == "smtp" else ""
    settings.smtp_port = int(values.get("SMTP_PORT", settings.smtp_port))
    settings.smtp_user = values.get("SMTP_USER", "") if settings.email_mode == "smtp" else ""
    settings.smtp_password = values.get("SMTP_PASSWORD", "") if settings.email_mode == "smtp" else ""
    settings.smtp_from = values.get("SMTP_FROM", settings.smtp_from)
    request.app.state.mailer = Mailer(settings)
    provider = request.app.state.hint_provider
    if hasattr(provider, "last_error"):
        provider.last_error = None
    return status_payload(request)
