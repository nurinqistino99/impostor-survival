from __future__ import annotations

from app import clock

from .helpers import guest, letter, profile_of, register, start, word


def timed(make_app, client_factory, seconds=180):
    app = make_app(game_time_limit_seconds=seconds)
    return app, client_factory(app)


def test_new_game_has_server_countdown(make_app, client_factory):
    app, c = timed(make_app, client_factory)
    register(c, "timer_a", "timer_a@example.com")
    g = start(c)
    assert g["time_limit_seconds"] == 180
    assert 175 <= g["seconds_left"] <= 180
    assert g["deadline_at"]


def test_timer_off_when_zero(client, app):
    register(client, "notimer", "notimer@example.com")
    g = start(client)
    assert g["seconds_left"] is None and g["deadline_at"] is None


def test_time_left_bonus_on_win(make_app, client_factory):
    app, c = timed(make_app, client_factory)
    register(c, "timer_b", "timer_b@example.com")
    gid = start(c, "ROCKET", app)["id"]
    clock.advance(60)
    g = word(c, gid, "ROCKET").json()["game"]
    base = 100 * 6 + 50 * 6
    assert base + 2 * 115 <= g["score"] <= base + 2 * 120
    assert g["seconds_left"] is None


def test_move_after_deadline_loses(make_app, client_factory):
    app, c = timed(make_app, client_factory)
    user = register(c, "timer_c", "timer_c@example.com")
    gid = start(c, "ROCKET", app)["id"]
    clock.advance(181)
    r = letter(c, gid, "R")
    assert r.status_code == 200
    body = r.json()
    assert [e["action"] for e in body["events"]] == ["timeout"]
    g = body["game"]
    assert g["status"] == "lost" and g["score"] == 0 and g["secret_word"] == "ROCKET"
    assert "R" not in g["guessed_letters"]
    p = profile_of(app, user["username"])
    assert (p.total_games, p.total_losses) == (1, 1)
    assert letter(c, gid, "O").status_code == 409


def test_lazy_expiry_on_read_and_new_game(make_app, client_factory):
    app, c = timed(make_app, client_factory)
    register(c, "timer_d", "timer_d@example.com")
    gid = start(c)["id"]
    clock.advance(200)
    g = c.get(f"/games/{gid}").json()["game"]
    assert g["status"] == "lost"
    assert g["moves"][-1]["action"] == "timeout"
    r = c.post("/games")
    assert r.status_code == 201 and r.json()["game"]["id"] != gid


def test_summary_and_latest_expire_too(make_app, client_factory):
    app, c = timed(make_app, client_factory)
    register(c, "timer_e", "timer_e@example.com")
    start(c)
    clock.advance(200)
    summary = c.get("/users/me/summary").json()
    assert summary["active_game"] is None
    assert summary["stats"]["total_losses"] == 1
    assert c.get("/games/latest").json()["game"]["status"] == "lost"


def test_guest_timer(make_app, client_factory):
    app, c = timed(make_app, client_factory, seconds=30)
    guest(c)
    gid = start(c)["id"]
    clock.advance(31)
    r = c.post(f"/games/{gid}/scan", json={"letter": "A"})
    assert r.json()["game"]["status"] == "lost"