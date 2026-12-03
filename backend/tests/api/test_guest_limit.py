from __future__ import annotations

from .helpers import guest, register, start, word


def test_guest_gets_exactly_one_mission(make_app, client_factory):
    app = make_app(guest_max_games=1)
    c = client_factory(app)
    guest(c)
    assert c.get("/users/me/summary").json()["stats"]["guest_games_left"] == 1
    first = c.post("/games")
    assert first.status_code == 201
    gid = first.json()["game"]["id"]
    again = c.post("/games")
    assert again.status_code == 200 and again.json()["game"]["id"] == gid
    assert c.get("/users/me/summary").json()["stats"]["guest_games_left"] == 0
    c.post(f"/games/{gid}/abandon")
    r = c.post("/games")
    assert r.status_code == 403 and r.json()["code"] == "guest_limit"


def test_guest_limit_after_finishing_and_upgrade_lifts_it(make_app, client_factory):
    app = make_app(guest_max_games=1)
    c = client_factory(app)
    guest(c)
    gid = start(c, "ROCKET", app)["id"]
    assert word(c, gid, "ROCKET").json()["game"]["status"] == "won"
    assert c.post("/games").json()["code"] == "guest_limit"
    register(c, "upgraded_guest", "upgraded_guest@example.com")
    assert c.post("/games").status_code == 201


def test_guest_limit_zero_means_unlimited(make_app, client_factory):
    app = make_app(guest_max_games=0)
    c = client_factory(app)
    guest(c)
    for _ in range(3):
        gid = c.post("/games").json()["game"]["id"]
        c.post(f"/games/{gid}/abandon")
    assert c.post("/games").status_code == 201
    assert c.get("/users/me/summary").json()["stats"]["guest_games_left"] is None


def test_users_have_no_guest_limit(make_app, client_factory):
    app = make_app(guest_max_games=1)
    c = client_factory(app)
    register(c, "real_user", "real_user@example.com")
    for _ in range(2):
        gid = c.post("/games").json()["game"]["id"]
        c.post(f"/games/{gid}/abandon")
    assert c.post("/games").status_code == 201