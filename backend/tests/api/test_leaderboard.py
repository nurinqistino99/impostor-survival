from __future__ import annotations

from sqlalchemy import update

from app import clock
from app.models import Game, PlayerProfile

from .helpers import guest, register, word, start


def set_stats(app, username: str, score: int, wins: int, games: int, wrong: list[int] | None = None) -> None:
    with app.state.db.session() as s:
        s.execute(
            update(PlayerProfile)
            .where(PlayerProfile.username == username)
            .values(total_score=score, total_wins=wins, total_games=games, total_losses=games - wins)
        )
        uid = s.query(PlayerProfile.user_id).filter(PlayerProfile.username == username).scalar()
        for w in wrong or []:
            s.add(Game(user_id=uid, secret_word="ROCKET", category="Space", lives=6, max_lives=6, rng_seed=1,
                       selected_character="red_shadow", status="won", wrong_guesses=w, score=0,
                       completed_at=clock.utcnow()))
        s.commit()


def build(client_factory, app):
    names = ["alpha", "bravo", "charlie", "delta", "echo", "fox_one", "fox_two"]
    clients = {}
    for n in names:
        c = client_factory()
        register(c, n, f"{n}@example.com")
        clients[n] = c
    set_stats(app, "alpha", 1000, 3, 5)
    set_stats(app, "bravo", 1000, 3, 5, wrong=[1, 1])
    set_stats(app, "charlie", 1000, 3, 5, wrong=[2, 2])
    set_stats(app, "delta", 1000, 4, 5)
    set_stats(app, "echo", 500, 1, 2)
    return clients


def test_ranking_order_and_tie_breaks(client_factory, app):
    clients = build(client_factory, app)
    data = clients["echo"].get("/leaderboard").json()
    order = [r["username"] for r in data["items"]]
    assert order[:5] == ["delta", "bravo", "charlie", "alpha", "echo"]
    foxes = [r for r in data["items"] if r["username"].startswith("fox")]
    assert [f["player_id"] for f in foxes] == sorted(f["player_id"] for f in foxes)
    assert [r["rank"] for r in data["items"]] == list(range(1, 8))
    assert [p["username"] for p in data["podium"]] == ["delta", "bravo", "charlie"]
    echo = next(r for r in data["items"] if r["username"] == "echo")
    assert echo["win_rate"] == 50.0 and echo["is_me"] is True
    assert data["my_rank"]["rank"] == 5
    zero = next(r for r in data["items"] if r["username"] == "fox_one")
    assert zero["total_games"] == 0 and zero["win_rate"] == 0.0
    for key in ("rank", "username", "player_id", "selected_character", "country_code", "total_wins",
                "total_games", "win_rate", "total_score"):
        assert key in data["items"][0]


def test_search_keeps_global_rank(client_factory, app):
    clients = build(client_factory, app)
    data = clients["alpha"].get("/leaderboard?q=CHAR").json()
    assert [(r["username"], r["rank"]) for r in data["items"]] == [("charlie", 3)]
    assert data["podium"] == []
    pid = data["items"][0]["player_id"]
    by_id = clients["alpha"].get(f"/leaderboard?q={pid.lower()}").json()["items"]
    assert [r["username"] for r in by_id] == ["charlie"]
    underscore = clients["alpha"].get("/leaderboard?q=_").json()["items"]
    assert {r["username"] for r in underscore} == {"fox_one", "fox_two"}
    assert data["my_rank"]["username"] == "alpha"


def test_my_rank_off_page_and_pagination(client_factory, app):
    clients = build(client_factory, app)
    page1 = clients["echo"].get("/leaderboard?page=1&page_size=2").json()
    assert len(page1["items"]) == 2 and page1["total"] == 7
    assert page1["my_rank"]["rank"] == 5
    page4 = clients["echo"].get("/leaderboard?page=4&page_size=2").json()
    assert [r["rank"] for r in page4["items"]] == [7]
    page9 = clients["echo"].get("/leaderboard?page=9&page_size=2").json()
    assert page9["items"] == [] and page9["total"] == 7
    assert clients["echo"].get("/leaderboard?page=0").status_code == 422
    assert clients["echo"].get("/leaderboard?page_size=51").status_code == 422


def test_fewer_than_three_and_guests_excluded(client_factory, app):
    a = client_factory()
    register(a, "lonely", "lonely@example.com")
    g = client_factory()
    guest(g)
    gid = start(g, "ROCKET", app)["id"]
    word(g, gid, "ROCKET")
    data = g.get("/leaderboard").json()
    assert data["total"] == 1 and len(data["podium"]) == 1
    assert data["my_rank"] is None
    anon = client_factory().get("/leaderboard").json()
    assert anon["items"][0]["username"] == "lonely"
