from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid", str_max_length=512)


class RegisterIn(Body):
    username: str
    email: str
    password: str
    confirm_password: str
    turnstile_token: str | None = None


class LoginIn(Body):
    identifier: str
    password: str
    remember: bool = False


class LogoutAllIn(Body):
    include_current: bool = False


class ForgotIn(Body):
    email: str
    turnstile_token: str | None = None


class ResetIn(Body):
    token: str
    password: str
    confirm_password: str


class UsernameIn(Body):
    username: str


class PasswordChangeIn(Body):
    current_password: str
    new_password: str
    confirm_password: str


class CharacterIn(Body):
    character: str


class CountryIn(Body):
    country_code: str | None = Field(default=None)


class PreferencesIn(Body):
    language: str | None = None
    tutorial_completed: bool | None = None
    sound: bool | None = None
    volume: int | None = None
    particles: bool | None = None
    screen_shake: bool | None = None
    reduce_motion: bool | None = None


class DeleteAccountIn(Body):
    password: str
    confirm_username: str


class LetterIn(Body):
    letter: str = Field(max_length=8)


class WordIn(Body):
    word: str = Field(max_length=64)


class ScanIn(Body):
    letter: str = Field(max_length=8)
