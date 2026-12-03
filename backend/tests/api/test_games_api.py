from __future__ import annotations

from sqlalchemy import select

from app.models import Game, GameMove

from .helpers import letter, profile_of, register, start, word


def test_create_returns_existing_active_game(client, app):
    register(client)
    first = client.post("/games")
    assert first.status_code == 201
    second = client.post("/games")
    assert second.status_code == 200
    assert second.json()["game"]["id"] == first.json()["game"]["id"]
    assert second.json()["created"] is False


def test_secret_never_in_responses_while_active(client, app):
    register(client)
    game = start(client, "ROCKET", app)
    gid = game["id"]
    bodies = [client.get(f"/games/{gid}").text, client.get("/games/latest").text]
    bodies.append(letter(client, gid, "R").text)
    bodies.append(letter(client, gid, "Z").text)
    bodies.append(word(client, gid, "POCKET").text)
    bodies.append(client.post(f"/games/{gid}/scan", json={"letter": "O"}).text)
    bodies.append(client.post(f"/games/{gid}/hint").text)
    bodies.append(client.get("/games?status=in_progress").text)
    bodies.append(client.get("/users/me/summary").text)
    for body in bodies:
        assert "ROCKET" not in body.upper(), body
    data = client.get(f"/games/{gid}").json()["game"]
    assert data["secret_word"] is None
    assert data["status"] == "in_progress"


def test_letter_flow_and_errors(client, app):
    register(client)
    gid = start(client, "PIZZA", app)["id"]
    r = letter(client, gid, "z")
    assert r.status_code == 200
    g = r.json()["game"]
    assert g["pattern"] == [None, None, "Z", "Z", None]
    assert g["lives"] == 6
    r = letter(client, gid, "Z")
    assert r.status_code == 409 and r.json()["code"] == "letter_already_guessed"
    assert client.get(f"/games/{gid}").json()["game"]["lives"] == 6
    r = letter(client, gid, "ab")
    assert r.status_code == 422 and r.json()["code"] == "invalid_letter"
    r = letter(client, gid, "Q")
    assert r.json()["game"]["lives"] == 5
    assert r.json()["game"]["wrong_letters"] == ["Q"]
    assert r.json()["game"]["status"] == "in_progress"


def test_word_rules(client, app):
    register(client)
    gid = start(client, "ROCKET", app)["id"]
    r = word(client, gid, "ROCK")
    assert r.status_code == 422 and r.json()["code"] == "word_length_mismatch"
    r = word(client, gid, "R0CKET")
    assert r.status_code == 422
    r = word(client, gid, "POCKET")
    assert r.json()["game"]["lives"] == 4
    r = word(client, gid, "rocket")
    g = r.json()["game"]
    assert g["status"] == "won"
    assert g["secret_word"] == "ROCKET"
    assert g["station_index"] == 5
    assert g["score"] == 100 * 4 + 50 * 6
    r = letter(client, gid, "A")
    assert r.status_code == 409 and r.json()["code"] == "game_over"


def test_loss_reveals_secret_and_blocks_actions(client, app):
    register(client)
    gid = start(client, "ROCKET", app)["id"]
    for value in ("AAAAAA", "BBBBBB", "DDDDDD"):
        r = word(client, gid, value)
    g = r.json()["game"]
    assert g["status"] == "lost" and g["lives"] == 0
    assert g["secret_word"] == "ROCKET" and g["score"] == 0
    for path, body in (
        ("guess-letter", {"letter": "R"}),
        ("guess-word", {"word": "ROCKET"}),
        ("scan", {"letter": "R"}),
        ("hint", None),
        ("abandon", None),
    ):
        r = client.post(f"/games/{gid}/{path}", json=body) if body else client.post(f"/games/{gid}/{path}")
        assert r.status_code == 409, path
    p = profile_of(app, client.get("/auth/me").json()["user"]["username"])
    assert (p.total_games, p.total_losses, p.total_wins, p.total_score) == (1, 1, 0, 0)


def test_scan_and_hint_via_api(client, app, hints):
    register(client)
    gid = start(client, "ROCKET", app)["id"]
    r = client.post(f"/games/{gid}/scan", json={"letter": "o"})
    assert r.status_code == 200
    assert r.json()["events"][0]["result"]["count"] == 1
    g = r.json()["game"]
    assert g["lives"] == 6 and g["scan_used"] and "O" not in g["guessed_letters"]
    assert client.post(f"/games/{gid}/scan", json={"letter": "R"}).json()["code"] == "scan_used"

    r = client.post(f"/games/{gid}/hint")
    assert r.status_code == 409 and r.json()["code"] == "hint_locked"
    assert hints.calls == 0
    letter(client, gid, "Z")
    letter(client, gid, "Q")
    hints.value = "It sounds like a ROCKET launch."
    r = client.post(f"/games/{gid}/hint")
    assert r.status_code == 200
    assert r.json()["events"][0]["result"]["source"] == "fixed"
    assert "ROCKET" not in r.text.upper()
    assert r.json()["game"]["lives"] == 3
    assert client.post(f"/games/{gid}/hint").json()["code"] == "hint_used"
    r = word(client, gid, "ROCKET")
    assert r.json()["game"]["score"] == 100 * 3 + 50 * 6 - 100


def test_ai_hint_used_when_safe_and_fallback_on_failure(client_factory, app, hints):
    c1 = client_factory()
    register(c1)
    gid = start(c1, "ROCKET", app)["id"]
    letter(c1, gid, "Z")
    letter(c1, gid, "Q")
    hints.value = "It flies to space on a tail of fire."
    r = c1.post(f"/games/{gid}/hint")
    assert r.json()["game"]["hint_text"] == "It flies to space on a tail of fire."

    c2 = client_factory()
    register(c2)
    gid2 = start(c2, "ROCKET", app)["id"]
    letter(c2, gid2, "Z")
    letter(c2, gid2, "Q")
    hints.fail = True
    r = c2.post(f"/games/{gid2}/hint")
    assert r.status_code == 200
    assert r.json()["events"][0]["result"]["source"] == "fixed"


def test_sabotage_recorded_and_blocks_letter(make_app, client_factory):
    app = make_app(sabotage_probability=1.0)
    c = client_factory(app)
    register(c)
    gid = start(c, "ROCKET", app)["id"]
    r = letter(c, gid, "Z")
    events = r.json()["events"]
    assert [e["action"] for e in events] == ["letter", "sabotage"]
    locked = r.json()["game"]["locked_letter"]
    assert locked and locked == events[1]["result"]["locked_letter"]
    blocked = letter(c, gid, locked)
    assert blocked.status_code == 409 and blocked.json()["code"] == "letter_locked"
    with app.state.db.session() as s:
        actions = s.scalars(select(GameMove.action).where(GameMove.game_id == gid).order_by(GameMove.move_number)).all()
        assert actions == ["letter", "sabotage"]
        assert s.get(Game, gid).locked_letter == locked
    other = next(ch for ch in "ROCKET" if ch != locked)
    r = letter(c, gid, other)
    assert r.json()["game"]["locked_letter"] is None


def test_abandon_counts_as_loss(client, app):
    user = register(client)
    gid = start(client)["id"]
    r = client.post(f"/games/{gid}/abandon")
    assert r.status_code == 200
    g = r.json()["game"]
    assert g["status"] == "abandoned" and g["score"] == 0 and g["secret_word"]
    p = profile_of(app, user["username"])
    assert (p.total_games, p.total_losses, p.total_wins) == (1, 1, 0)
    assert client.post("/games").status_code == 201


def test_history_list_detail_and_filters(client, app):
    register(client)
    for _ in range(2):
        gid = start(client, "ROCKET", app)["id"]
        word(client, gid, "ROCKET")
    gid = start(client)["id"]
    client.post(f"/games/{gid}/abandon")
    active = start(client)["id"]
    data = client.get("/games").json()
    assert data["total"] == 3
    assert all(item["secret_word"] for item in data["items"])
    assert client.get("/games?status=won").json()["total"] == 2
    assert client.get("/games?status=abandoned").json()["total"] == 1
    inprog = client.get("/games?status=in_progress").json()["items"]
    assert len(inprog) == 1 and inprog[0]["secret_word"] is None and inprog[0]["id"] == active
    by_score = client.get("/games?sort=score").json()["items"]
    assert by_score[0]["score"] >= by_score[-1]["score"]
    assert client.get("/games?status=bogus").status_code == 422
    detail = client.get(f"/games/{gid}").json()["game"]
    assert [m["action"] for m in detail["moves"]] == ["abandon"]
    page = client.get("/games?page=2&page_size=2").json()
    assert len(page["items"]) == 1


def test_station_index_from_backend(client, app):
    register(client)
    gid = start(client, "ABCDEFGHIJ", app)["id"]
    stations = []
    for ch in "ABCDEFGHI":
        stations.append(letter(client, gid, ch).json()["game"]["station_index"])
    assert stations == sorted(stations) and stations[-1] == 4
    letter(client, gid, "Z")
    assert client.get(f"/games/{gid}").json()["game"]["station_index"] == 4
    assert letter(client, gid, "J").json()["game"]["station_index"] == 5
