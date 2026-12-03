"""Optional AI hint writer. It only returns candidate text; the engine checks it."""
from __future__ import annotations

import json
import logging
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field

from .config import Settings

log = logging.getLogger("impostor.hints")

HintProvider = Callable[[str, str], "str | None"]

SYSTEM_PROMPT = (
    "You write one short, friendly sentence that hints at a secret English word for a "
    "word-guessing game. Never write the word itself, any part of it, or its spelling. "
    "Reply with the sentence only, at most 150 characters."
)


@dataclass
class CallRecord:
    seconds: float
    input_tokens: int
    output_tokens: int
    ok: bool
    retries: int = 0
    error: str | None = None


@dataclass
class Meter:
    """Times and counts every model call (used by the cost report)."""

    calls: list[CallRecord] = field(default_factory=list)

    def add(self, record: CallRecord) -> None:
        self.calls.append(record)


def _post_json(url: str, payload: dict, headers: dict[str, str], timeout: float) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
        return json.loads(resp.read().decode())


def _http_error_detail(exc: urllib.error.HTTPError) -> str:
    """Short, key-free description of an API error, e.g. 'HTTP 400: Unsupported parameter: max_tokens'."""
    message = ""
    try:
        raw = exc.read().decode() if exc.fp is not None else ""
        body = json.loads(raw or "{}")
        err = body.get("error", body) if isinstance(body, dict) else body
        message = str(err.get("message", "")) if isinstance(err, dict) else str(err)
    except Exception:
        message = ""
    message = " ".join(message.split())[:160]
    return f"HTTP {exc.code}: {message}" if message else f"HTTP {exc.code}"


def verify_openai_key(api_key: str, base_url: str = "", timeout: float = 10.0) -> tuple[bool, str | None]:
    """One tiny, free request (list models) to check a key. Returns (ok, error_code)."""
    if not api_key or not api_key.strip():
        return False, "key_missing"
    base = (base_url or "https://api.openai.com/v1").rstrip("/")
    req = urllib.request.Request(f"{base}/models", headers={"Authorization": f"Bearer {api_key.strip()}"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
            return (200 <= resp.status < 300), None
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            return False, "key_rejected"
        if exc.code == 429:
            return False, "key_no_credit"
        return False, "key_check_failed"
    except Exception:
        return False, "network_error"


class AIHintProvider:
    """Calls the model for hint text. Never raises; records the last problem."""

    def __init__(self, settings: Settings, meter: Meter | None = None) -> None:
        self.settings = settings
        self.meter = meter
        self.last_error: str | None = None
        self.last_detail: str | None = None

    def __call__(self, word: str, category: str) -> str | None:
        settings = self.settings
        if not settings.llm_api_key:
            self.last_error = None
            return None
        user = f"Category: {category}. Secret word: {word}."
        started = time.perf_counter()
        self.last_detail = None
        retries = 0
        in_tok = out_tok = 0
        try:
            if settings.llm_provider == "anthropic":
                text, in_tok, out_tok = self._anthropic(user)
            else:
                text, in_tok, out_tok, retries = self._openai(user)
            if text is None:
                self.last_detail = "empty reply from the model"
            self.last_error = None
            self._record(started, in_tok, out_tok, text is not None, retries)
            return text
        except urllib.error.HTTPError as exc:
            self.last_error = "key_rejected" if exc.code in (401, 403) else ("key_no_credit" if exc.code == 429 else "ai_failed")
            self.last_detail = _http_error_detail(exc)
            log.warning("AI hint failed, using fixed hint (%s)", self.last_detail)
        except Exception as exc:
            self.last_error = "ai_failed"
            self.last_detail = type(exc).__name__
            log.warning("AI hint failed, using fixed hint (%s)", self.last_detail)
        self._record(started, in_tok, out_tok, False, retries)
        return None

    def _openai(self, user: str) -> tuple[str | None, int, int, int]:
        settings = self.settings
        base = settings.llm_base_url or "https://api.openai.com/v1"
        url = f"{base.rstrip('/')}/chat/completions"
        headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user},
        ]
        retries = 0
        try:
            # current OpenAI models: max_completion_tokens and the default temperature
            data = _post_json(
                url,
                {"model": settings.llm_model, "messages": messages, "max_completion_tokens": 400},
                headers,
                settings.llm_timeout,
            )
        except urllib.error.HTTPError as first:
            if first.code != 400:
                raise
            # older models and OpenAI-compatible servers: classic parameters, one retry
            retries = 1
            data = _post_json(
                url,
                {"model": settings.llm_model, "messages": messages, "max_tokens": 80, "temperature": 0.7},
                headers,
                settings.llm_timeout,
            )
        usage = data.get("usage", {}) or {}
        content = data["choices"][0]["message"].get("content")
        text = content.strip() if isinstance(content, str) and content.strip() else None
        return text, int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0)), retries

    def _anthropic(self, user: str) -> tuple[str | None, int, int]:
        settings = self.settings
        base = settings.llm_base_url or "https://api.anthropic.com/v1"
        data = _post_json(
            f"{base.rstrip('/')}/messages",
            {
                "model": settings.llm_model,
                "max_tokens": 80,
                "system": SYSTEM_PROMPT,
                "messages": [{"role": "user", "content": user}],
            },
            {"x-api-key": settings.llm_api_key, "anthropic-version": "2023-06-01"},
            settings.llm_timeout,
        )
        usage = data.get("usage", {}) or {}
        parts = [p.get("text", "") for p in data.get("content", []) if isinstance(p, dict)]
        text = "".join(parts).strip() or None
        return text, int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0))

    def _record(self, started: float, in_tok: int, out_tok: int, ok: bool, retries: int = 0) -> None:
        if self.meter is not None:
            self.meter.add(
                CallRecord(time.perf_counter() - started, in_tok, out_tok, ok, retries, self.last_detail)
            )


def make_provider(settings: Settings, meter: Meter | None = None) -> AIHintProvider:
    return AIHintProvider(settings, meter)