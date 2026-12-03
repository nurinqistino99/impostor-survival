"""Optional AI hint writer. It only returns candidate text; the engine checks it."""
from __future__ import annotations

import json
import logging
import urllib.request
from collections.abc import Callable

from .config import Settings

log = logging.getLogger("impostor.hints")

HintProvider = Callable[[str, str], "str | None"]

SYSTEM_PROMPT = (
    "You write one short, friendly sentence that hints at a secret English word for a "
    "word-guessing game. Never write the word itself, any part of it, or its spelling. "
    "Reply with the sentence only, at most 150 characters."
)


def _post_json(url: str, payload: dict, headers: dict[str, str], timeout: float) -> dict:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", **headers},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310
        return json.loads(resp.read().decode())


def make_provider(settings: Settings) -> HintProvider:
    def provider(word: str, category: str) -> str | None:
        if not settings.llm_api_key:
            return None
        user = f"Category: {category}. Secret word: {word}."
        try:
            if settings.llm_provider == "anthropic":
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
                parts = [p.get("text", "") for p in data.get("content", []) if isinstance(p, dict)]
                return "".join(parts).strip() or None
            base = settings.llm_base_url or "https://api.openai.com/v1"
            data = _post_json(
                f"{base.rstrip('/')}/chat/completions",
                {
                    "model": settings.llm_model,
                    "max_tokens": 80,
                    "temperature": 0.7,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user},
                    ],
                },
                {"Authorization": f"Bearer {settings.llm_api_key}"},
                settings.llm_timeout,
            )
            content = data["choices"][0]["message"]["content"]
            return content.strip() if isinstance(content, str) else None
        except Exception as exc:
            log.warning("AI hint failed, using fixed hint (%s)", type(exc).__name__)
            return None

    return provider
