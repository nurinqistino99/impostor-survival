from __future__ import annotations

import json
import logging
import urllib.parse
import urllib.request

from .config import Settings
from .errors import ApiError

log = logging.getLogger("impostor.turnstile")
VERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"


def verify(settings: Settings, token: str | None, ip: str) -> None:
    if not settings.turnstile_enabled:
        return
    if not token:
        raise ApiError(400, "captcha_required", "Please complete the security check.")
    data = urllib.parse.urlencode(
        {"secret": settings.turnstile_secret, "response": token, "remoteip": ip}
    ).encode()
    try:
        with urllib.request.urlopen(VERIFY_URL, data=data, timeout=8) as resp:  # noqa: S310
            ok = bool(json.loads(resp.read().decode()).get("success"))
    except Exception:
        log.warning("turnstile verification request failed")
        ok = False
    if not ok:
        raise ApiError(400, "captcha_failed", "The security check failed. Please try again.")
