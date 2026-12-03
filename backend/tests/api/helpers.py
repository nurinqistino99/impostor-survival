from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.models import Game, PlayerProfile, User

PASSWORD = "Sup3rSecret!"


# ---------- helpers ----------

_counter = {"n": 0}


def register(client: TestClient, username: str | None = None, email: str | None = None, password: str = PASSWORD) -> dict:
    _counter["n"] += 1
    username = username or f"pilot{_counter['n']}"
    email = email or f"{username.lower()}@example.com"
    r = client.post(
        "/auth/register",
        json={"username": username, "email": email, "password": password, "confirm_password": password},
    )
    assert r.status_code == 201, r.text
    return r.json()["user"]


def guest(client: TestClient) -> dict:
    r = client.post("/guest/session")
    assert r.status_code in (200, 201), r.text
    return r.json()["guest"]


def start(client: TestClient, word: str | None = None, app: FastAPI | None = None) -> dict:
    r = client.post("/games")
    assert r.status_code in (200, 201), r.text
    game = r.json()["game"]
    if word is not None:
        assert app is not None
        set_secret(app, game["id"], word)
        game = client.get(f"/games/{game['id']}").json()["game"]
    return game


def set_secret(app: FastAPI, game_id: str, word: str) -> None:
    with app.state.db.session() as s:
        s.execute(
            update(Game)
            .where(Game.id == game_id)
            .values(secret_word=word, category="Space")
            .execution_options(synchronize_session=False)
        )
        s.commit()


def secret_of(app: FastAPI, game_id: str) -> str:
    with app.state.db.session() as s:
        return s.scalar(select(Game.secret_word).where(Game.id == game_id))


def profile_of(app: FastAPI, username: str) -> PlayerProfile:
    with app.state.db.session() as s:
        return s.scalar(select(PlayerProfile).where(PlayerProfile.username == username))


def user_of(app: FastAPI, email: str) -> User:
    with app.state.db.session() as s:
        return s.scalar(select(User).where(User.email == email))


def letter(client: TestClient, game_id: str, value: str):
    return client.post(f"/games/{game_id}/guess-letter", json={"letter": value})


def word(client: TestClient, game_id: str, value: str):
    return client.post(f"/games/{game_id}/guess-word", json={"word": value})


def win_game(client: TestClient, app: FastAPI, secret: str = "ROCKET") -> dict:
    game = start(client, secret, app)
    r = word(client, game["id"], secret)
    assert r.status_code == 200, r.text
    return r.json()


def lose_game(client: TestClient, app: FastAPI) -> dict:
    game = start(client, "ROCKET", app)
    for value in ("ZEBRA", "QUILTS", "JUMPSS"):
        r = word(client, game["id"], value[:6].ljust(6, "Z"))
    assert r.json()["game"]["status"] == "lost", r.text
    return r.json()
