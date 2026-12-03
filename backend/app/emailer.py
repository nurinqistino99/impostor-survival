from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from .config import Settings
from .constants import PRIMARY_TAGLINE

log = logging.getLogger("impostor.email")

TEMPLATES: dict[str, dict[str, tuple[str, str]]] = {
    "en": {
        "reset": (
            "Reset your access code",
            "Hello {username},\n\nSomeone asked to reset the access code for your crew account.\n"
            "Open this link within 30 minutes to choose a new one:\n\n{link}\n\n"
            "If this was not you, ignore this email. Your access code stays the same.\n\n"
            "Impostor Survival - " + PRIMARY_TAGLINE,
        ),
        "password_changed": (
            "Your access code was changed",
            "Hello {username},\n\nThe access code for your crew account was just changed and "
            "all other devices were logged out.\n\nIf this was not you, reset your access code "
            "now from the login page.\n\nImpostor Survival - " + PRIMARY_TAGLINE,
        ),
    },
    "ms": {
        "reset": (
            "Tetapkan semula kod akses anda",
            "Helo {username},\n\nSeseorang meminta untuk menetapkan semula kod akses akaun krew anda.\n"
            "Buka pautan ini dalam masa 30 minit untuk memilih kod baharu:\n\n{link}\n\n"
            "Jika ini bukan anda, abaikan e-mel ini. Kod akses anda tidak berubah.\n\n"
            "Impostor Survival - Teka perkataan. Larikan diri dari airlock.",
        ),
        "password_changed": (
            "Kod akses anda telah ditukar",
            "Helo {username},\n\nKod akses akaun krew anda baru sahaja ditukar dan semua peranti "
            "lain telah dilog keluar.\n\nJika ini bukan anda, tetapkan semula kod akses anda "
            "sekarang dari halaman log masuk.\n\nImpostor Survival - Teka perkataan. Larikan diri dari airlock.",
        ),
    },
}


SMTP_PRESETS: dict[str, tuple[str, int]] = {
    "gmail.com": ("smtp.gmail.com", 587),
    "googlemail.com": ("smtp.gmail.com", 587),
    "outlook.com": ("smtp-mail.outlook.com", 587),
    "hotmail.com": ("smtp-mail.outlook.com", 587),
    "live.com": ("smtp-mail.outlook.com", 587),
    "msn.com": ("smtp-mail.outlook.com", 587),
    "yahoo.com": ("smtp.mail.yahoo.com", 587),
    "ymail.com": ("smtp.mail.yahoo.com", 587),
}


def guess_smtp(address: str) -> tuple[str, int] | None:
    domain = address.rsplit("@", 1)[-1].strip().lower()
    return SMTP_PRESETS.get(domain)


def send_test_email(host: str, port: int, user: str, password: str, starttls: bool = True) -> None:
    """Send one test message from the address to itself. Raises on failure."""
    msg = EmailMessage()
    msg["From"] = user
    msg["To"] = user
    msg["Subject"] = "Impostor Survival: test email"
    msg.set_content("Your email settings work. Forgot password is now on.\n\n" + PRIMARY_TAGLINE)
    with smtplib.SMTP(host, port, timeout=15) as smtp:
        if starttls:
            smtp.starttls()
        smtp.login(user, password)
        smtp.send_message(msg)


def render(template: str, language: str, **values: str) -> tuple[str, str]:
    lang = language if language in TEMPLATES else "en"
    subject, body = TEMPLATES[lang][template]
    return subject, body.format(**values)


class Mailer:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.outbox: list[EmailMessage] = []

    def send(self, to: str, template: str, language: str, **values: str) -> None:
        subject, body = render(template, language, **values)
        msg = EmailMessage()
        msg["From"] = self.settings.smtp_from
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(body)
        if self.settings.email_mode == "off":
            log.info("email not sent: password reset is off (template=%s)", template)
            return
        if self.settings.email_mode != "smtp":
            self.outbox.append(msg)
            print(f"\n[EMAIL_MODE=dev] To: {to}\nSubject: {subject}\n\n{body}\n", flush=True)
            return
        try:
            with smtplib.SMTP(self.settings.smtp_host, self.settings.smtp_port, timeout=15) as smtp:
                if self.settings.smtp_starttls:
                    smtp.starttls()
                if self.settings.smtp_user:
                    smtp.login(self.settings.smtp_user, self.settings.smtp_password)
                smtp.send_message(msg)
        except Exception:
            log.exception("email send failed (template=%s)", template)
