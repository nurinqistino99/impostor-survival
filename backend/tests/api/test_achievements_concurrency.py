from __future__ import annotations

import threading

from sqlalchemy import func, select, update

from app.deps import Owner
from app.engine.rules import EngineError
from app.errors import ApiError
from app.models import Achievement, Game, PlayerProfile, UserAchievement
from app.services import games as svc

from .helpers import letter, lose_game, register, start, win_game, word


def codes(result: dict) -> set[str]:
    return {a["code"] for a in result["achievements_unlocked"]}


def owned(app, username: str) -> list[str]:
    with app.state.db.session() as s:
        uid = s.scalar(select(PlayerProfile.user_id).where(PlayerProfile.username == username))
        return list(
            s.scalars(
                select(Achievement.code).join(UserAchievement, UserAchievement.achievement_id == Achievement.id)
                .where(UserAchievement.user_id == uid)
            )
        )


def test_perfect_first_win_awards_set(client, app):
    register(client, "ace", "ace@example.com")
    result = win_game(client, app)
    assert codes(result) == {"first_escape", "perfect_run", "no_help_needed", "speed_runner"}
    again = win_game(client, app)
    assert codes(again) == set()
    assert sorted(owned(app, "ace")) == sorted(["first_escape", "perfect_run", "no_help_needed", "speed_runner"])


def test_close_call_and_helped_win(client, app):
    register(client, "close", "close@example.com")
    gid = start(client, "ROCKET", app)["id"]
    for ch in "ABDFG":
        letter(client, gid, ch)
    r = word(client, gid, "ROCKET")
    assert r.json()["game"]["lives"] == 1
    assert codes(r.json()) == {"first_escape", "close_call", "no_help_needed"}

    gid = start(client, "ROCKET", app)["id"]
    client.post(f"/games/{gid}/scan", json={"letter": "R"})
    r = word(client, gid, "ROCKET")
    assert "no_help_needed" not in codes(r.json())


def test_streak_five_and_reset(client, app):
    register(client, "streaky", "streaky@example.com")
    for _ in range(4):
        win_game(client, app)
    lose_game(client, app)
    for _ in range(4):
        assert "streak_5" not in codes(win_game(client, app))
    gid = start(client)["id"]
    client.post(f"/games/{gid}/abandon")
    for _ in range(4):
        win_game(client, app)
    assert "streak_5" in codes(win_game(client, app))
    summary = client.get("/users/me/summary").json()
    assert summary["stats"]["current_streak"] == 5


def test_survivor_and_veteran_thresholds(client, app):
    register(client, "vet", "vet@example.com")
    with app.state.db.session() as s:
        s.execute(update(PlayerProfile).where(PlayerProfile.username == "vet").values(total_wins=9, total_games=24))
        s.commit()
    result = win_game(client, app)
    assert {"survivor_10", "veteran"} <= codes(result)
    assert "survivor_50" not in codes(result)
    with app.state.db.session() as s:
        s.execute(update(PlayerProfile).where(PlayerProfile.username == "vet").values(total_wins=49))
        s.commit()
    assert "survivor_50" in codes(win_game(client, app))


def test_veteran_on_loss(client, app):
    register(client, "loser", "loser@example.com")
    with app.state.db.session() as s:
        s.execute(update(PlayerProfile).where(PlayerProfile.username == "loser").values(total_games=24))
        s.commit()
    assert codes(lose_game(client, app)) == {"veteran"}


def _owner(app, username: str) -> Owner:
    with app.state.db.session() as s:
        uid = s.scalar(select(PlayerProfile.user_id).where(PlayerProfile.username == username))
    return Owner("user", uid)


def _race(app, owner, gid, action, values):
    results: list[object] = []
    barrier = threading.Barrier(len(values))

    def run(value):
        barrier.wait()
        try:
            results.append(svc.play(app.state.db, app.state.settings, owner, gid, action, value, None))
        except (EngineError, ApiError) as exc:
            results.append(exc)

    threads = [threading.Thread(target=run, args=(v,)) for v in values]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


def test_concurrent_same_letter_costs_one_life(client, app):
    register(client, "racer", "racer@example.com")
    gid = start(client, "ROCKET", app)["id"]
    results = _race(app, _owner(app, "racer"), gid, "letter", ["Z"] * 6)
    ok = [r for r in results if isinstance(r, dict)]
    assert len(ok) == 1
    assert all(getattr(r, "code", None) in ("letter_already_guessed", "conflict") for r in results if r not in ok)
    assert client.get(f"/games/{gid}").json()["game"]["lives"] == 5


def test_concurrent_different_letters_no_lost_update(client, app):
    register(client, "racer2", "racer2@example.com")
    gid = start(client, "ROCKET", app)["id"]
    results = _race(app, _owner(app, "racer2"), gid, "letter", list("ZQXJ"))
    ok = [r for r in results if isinstance(r, dict)]
    game = client.get(f"/games/{gid}").json()["game"]
    assert game["lives"] == 6 - len(ok)
    assert len(game["guessed_letters"]) == len(ok)
    assert len(game["moves"]) == len(ok)


def test_concurrent_finish_only_once(client, app):
    register(client, "finisher", "finisher@example.com")
    gid = start(client, "ROCKET", app)["id"]
    results = _race(app, _owner(app, "finisher"), gid, "word", ["ROCKET"] * 5)
    ok = [r for r in results if isinstance(r, dict)]
    assert len(ok) == 1
    with app.state.db.session() as s:
        profile = s.scalar(select(PlayerProfile).where(PlayerProfile.username == "finisher"))
        assert (profile.total_games, profile.total_wins) == (1, 1)
        count = s.scalar(select(func.count(UserAchievement.id)).where(UserAchievement.user_id == profile.user_id))
        assert count == 4
        assert s.get(Game, gid).status == "won"
