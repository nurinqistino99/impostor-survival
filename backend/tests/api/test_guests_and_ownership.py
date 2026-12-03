from __future__ import annotations

import re

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app import clock
from app.models import Game, GuestSession, PlayerProfile, UserAchievement

from .helpers import PASSWORD, guest, letter, register, start, word


def test_guest_session_creation(client, app):
    g = guest(client)
    assert re.fullmatch(r"GUEST-\d{4}", g["display_name"])
    token = client.cookies.get("imp_guest")
    assert token
    with app.state.db.session() as s:
        row = s.scalar(select(GuestSession))
        assert row.token_hash != token and len(row.token_hash) == 64
    assert client.get("/guest/me").json()["guest"]["display_name"] == g["display_name"]
    again = client.post("/guest/session")
    assert again.status_code == 200
    assert again.json()["guest"]["display_name"] == g["display_name"]


def test_guest_plays_with_same_engine_and_no_stats(client, app):
    guest(client)
    gid = start(client, "ROCKET", app)["id"]
    assert "ROCKET" not in client.get(f"/games/{gid}").text
    r = word(client, gid, "ROCKET")
    g = r.json()["game"]
    assert g["status"] == "won" and g["score"] > 0
    assert r.json()["achievements_unlocked"] == []
    with app.state.db.session() as s:
        assert s.scalar(select(UserAchievement)) is None
        assert s.scalar(select(PlayerProfile)) is None
    assert client.get("/leaderboard").json()["total"] == 0
    summary = client.get("/users/me/summary").json()
    assert summary["kind"] == "guest"
    assert summary["stats"]["rank"] is None and summary["achievements"] == []
    assert summary["stats"]["total_wins"] == 1
    assert "player_id" not in client.get("/guest/me").text


def test_guest_cannot_use_account_features(client):
    guest(client)
    assert client.patch("/users/me/username", json={"username": "newname"}).status_code == 403
    body = {"current_password": "x" * 8, "new_password": "y" * 8, "confirm_password": "y" * 8}
    r = client.patch("/users/me/password", json=body)
    assert r.status_code == 403 and r.json()["code"] == "account_required"
    assert client.get("/auth/me").status_code == 401


def test_guest_profile_choices_and_upgrade(client, app):
    guest(client)
    assert client.patch("/users/me/character", json={"character": "blue_guardian"}).status_code == 200
    assert client.patch("/users/me/country", json={"country_code": "my"}).json()["guest"]["country_code"] == "MY"
    assert client.patch("/users/me/country", json={"country_code": "XX"}).status_code == 422
    assert client.patch("/users/me/character", json={"character": "pikachu"}).status_code == 422
    client.patch("/users/me/preferences", json={"language": "ms", "tutorial_completed": True})
    gid = start(client)["id"]
    letter(client, gid, "E")
    user = register(client, "upgraded", "upgraded@example.com")
    assert user["selected_character"] == "blue_guardian"
    assert user["country_code"] == "MY"
    assert user["language"] == "ms"
    assert user["preferences"]["tutorial_completed"] is False
    assert user["total_games"] == 0
    assert client.get("/games").json()["total"] == 0
    assert client.get("/games/latest").json()["game"] is None
    with app.state.db.session() as s:
        assert s.scalar(select(GuestSession)) is None
        assert s.get(Game, gid) is None


def test_guest_expiry_removes_session_and_games(client, app):
    guest(client)
    gid = start(client)["id"]
    clock.advance(25 * 3600)
    assert client.get("/guest/me").status_code == 401
    assert client.get(f"/games/{gid}").status_code == 401
    with app.state.db.session() as s:
        assert s.get(Game, gid) is None


def test_guest_activity_extends_expiry(client):
    guest(client)
    for _ in range(3):
        clock.advance(20 * 3600)
        assert client.get("/guest/me").status_code == 200


@pytest.mark.parametrize("both", [True, False])
def test_games_check_constraint(app, client, both):
    user = register(client, "owner", "owner@example.com")
    with app.state.db.session() as s:
        uid = s.scalar(select(PlayerProfile.user_id).where(PlayerProfile.player_id == user["player_id"]))
        gs = GuestSession(token_hash="h" * 64, display_name="GUEST-0001", selected_character="red_shadow",
                          language="en", preferences={}, expires_at=clock.utcnow())
        s.add(gs)
        s.commit()
        game = Game(
            user_id=uid if both else None,
            guest_session_id=gs.id if both else None,
            secret_word="ROCKET", category="Space", lives=6, max_lives=6, rng_seed=1,
            selected_character="red_shadow", status="won",
        )
        s.add(game)
        with pytest.raises(IntegrityError):
            s.commit()


def test_ownership_rules(client_factory, app):
    anon, u1, u2, g1, g2 = (client_factory() for _ in range(5))
    assert anon.post("/games").status_code == 401
    assert anon.get("/games").status_code == 401
    register(u1, "alpha", "alpha@example.com")
    register(u2, "bravo", "bravo@example.com")
    guest(g1)
    guest(g2)
    u1_game = start(u1)["id"]
    g1_game = start(g1)["id"]
    for other, gid in ((u2, u1_game), (g1, u1_game), (g2, g1_game), (u2, g1_game), (anon, u1_game)):
        r = other.get(f"/games/{gid}")
        assert r.status_code in (401, 404)
        if other is not anon:
            assert r.status_code == 404
            assert letter(other, gid, "A").status_code == 404
            assert other.post(f"/games/{gid}/abandon").status_code == 404
    assert anon.get("/leaderboard").status_code == 200
    assert g1.get("/leaderboard").status_code == 200


def test_persistence_across_restart_and_relogin(make_app, client_factory):
    app1 = make_app()
    c1 = client_factory(app1)
    register(c1, "persist", "persist@example.com")
    gid = start(c1, "ROCKET", app1)["id"]
    letter(c1, gid, "R")
    letter(c1, gid, "Z")
    before = c1.get(f"/games/{gid}").json()["game"]
    app1.state.db.dispose()

    app2 = make_app()
    c2 = client_factory(app2)
    assert c2.post("/auth/login", json={"identifier": "persist", "password": PASSWORD}).status_code == 200
    latest = c2.get("/games/latest").json()["game"]
    assert latest["id"] == gid
    for key in ("lives", "guessed_letters", "pattern", "station_index", "wrong_guesses", "status"):
        assert latest[key] == before[key]
    r = c2.post("/games")
    assert r.status_code == 200 and r.json()["game"]["id"] == gid
    assert word(c2, gid, "ROCKET").json()["game"]["status"] == "won"


def test_guest_game_survives_restart(make_app, client_factory):
    app1 = make_app()
    c = client_factory(app1)
    guest(c)
    gid = start(c)["id"]
    jar = c.cookies
    app1.state.db.dispose()
    app2 = make_app()
    c2 = client_factory(app2)
    c2.cookies = jar
    assert c2.get(f"/games/{gid}").status_code == 200


def test_one_active_game_index(app, client):
    register(client, "solo", "solo@example.com")
    gid = start(client)["id"]
    with app.state.db.session() as s:
        first = s.get(Game, gid)
        s.add(Game(user_id=first.user_id, secret_word="COMET", category="Space", lives=6, max_lives=6,
                   rng_seed=2, selected_character="red_shadow", status="in_progress"))
        with pytest.raises(IntegrityError):
            s.commit()
