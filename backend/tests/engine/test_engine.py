import json
import re
from dataclasses import asdict

import pytest

from app.engine import rules
from app.engine.rules import EngineError, GameState
from app.engine.words import CATEGORIES, WORDS, WordEntry


def make(word="ROCKET", lives=6, seed=1, **kw) -> GameState:
    state = rules.new_game(WordEntry(word, "Space", "A test hint without the answer."), seed)
    state.lives = lives
    for key, value in kw.items():
        setattr(state, key, value)
    return state


def no_sab(state, letter):
    return rules.guess_letter(state, letter, sabotage_probability=0)


def test_word_list_rules():
    assert len(WORDS) >= 40
    assert len(CATEGORIES) >= 4
    seen = set()
    for entry in WORDS:
        assert re.fullmatch(r"[A-Z]{4,12}", entry.word), entry.word
        assert entry.word not in seen
        seen.add(entry.word)
        assert entry.hint.strip()
        assert entry.word.lower() not in entry.hint.lower(), entry.word
        assert rules.is_safe_hint(entry.hint, entry.word), entry.word


def test_correct_letter_opens_all_positions():
    state = make("COMET")
    out = no_sab(state, "c")
    assert out.main.result["correct"] is True
    assert out.main.result["positions"] == [0]
    assert state.lives == 6
    state2 = make("PIZZA")
    out2 = no_sab(state2, "z")
    assert out2.main.result["positions"] == [2, 3]
    assert rules.pattern(state2) == [None, None, "Z", "Z", None]


def test_wrong_letter_costs_one_life_and_does_not_move():
    state = make("ROCKET")
    no_sab(state, "R")
    station = state.station_index
    out = no_sab(state, "Z")
    assert out.main.result["correct"] is False
    assert state.lives == 5
    assert state.wrong_guesses == 1
    assert state.station_index == station
    assert state.status == rules.IN_PROGRESS


def test_repeated_letter_rejected_without_cost():
    state = make()
    no_sab(state, "Q")
    snapshot = asdict(state)
    with pytest.raises(EngineError) as err:
        no_sab(state, "q")
    assert err.value.status == 409
    assert err.value.code == "letter_already_guessed"
    assert asdict(state) == snapshot


@pytest.mark.parametrize("bad", ["", "AB", "1", "é", " ", None, 5])
def test_invalid_letter_is_422(bad):
    state = make()
    with pytest.raises(EngineError) as err:
        no_sab(state, bad)
    assert err.value.status == 422


def test_full_word_correct_wins_immediately():
    state = make("ROCKET")
    no_sab(state, "R")
    out = rules.guess_word(state, " rocket ", sabotage_probability=0)
    assert out.main.result["correct"] is True
    assert state.status == rules.WON
    assert state.station_index == rules.WIN_STATION


def test_full_word_wrong_costs_two_with_floor_zero():
    state = make("ROCKET")
    rules.guess_word(state, "POCKET", sabotage_probability=0)
    assert state.lives == 4
    state = make("ROCKET", lives=1)
    rules.guess_word(state, "POCKET", sabotage_probability=0)
    assert state.lives == 0
    assert state.status == rules.LOST


@pytest.mark.parametrize("bad,code", [("ROCK", "word_length_mismatch"), ("ROCKETS", "word_length_mismatch"), ("R0CKET", "invalid_word"), ("", "invalid_word")])
def test_word_validation_is_422_without_cost(bad, code):
    state = make("ROCKET")
    snapshot = asdict(state)
    with pytest.raises(EngineError) as err:
        rules.guess_word(state, bad)
    assert err.value.status == 422
    assert err.value.code == code
    assert asdict(state) == snapshot


def test_scan_once_no_life_cost_score_penalty():
    state = make("PIZZA")
    out = rules.scan(state, "z")
    assert out.main.result["count"] == 2
    assert state.lives == 6
    assert "Z" not in state.guessed_letters
    assert state.scan_used and state.scan_letter == "Z"
    with pytest.raises(EngineError) as err:
        rules.scan(state, "P")
    assert err.value.code == "scan_used"
    rules.guess_word(state, "PIZZA", sabotage_probability=0)
    assert state.score == 100 * 6 + 50 * 4 - 100


def test_scan_rejects_guessed_letter():
    state = make("PIZZA")
    no_sab(state, "P")
    with pytest.raises(EngineError) as err:
        rules.scan(state, "P")
    assert err.value.code == "letter_already_guessed"
    assert state.scan_used is False


def test_hint_needs_two_wrong_guesses():
    state = make("ROCKET")
    with pytest.raises(EngineError) as err:
        rules.use_hint(state, None)
    assert err.value.code == "hint_locked"
    no_sab(state, "Z")
    with pytest.raises(EngineError):
        rules.use_hint(state, None)
    no_sab(state, "Q")
    out = rules.use_hint(state, None)
    assert out.main.result["source"] == "fixed"
    assert out.main.result["life_cost"] == 1
    assert state.lives == 3
    with pytest.raises(EngineError) as err:
        rules.use_hint(state, None)
    assert err.value.code == "hint_used"


def test_hint_costs_no_life_at_one_life():
    state = make("ROCKET", lives=1, wrong_guesses=2)
    out = rules.use_hint(state, None)
    assert out.main.result["life_cost"] == 0
    assert state.lives == 1
    assert state.status == rules.IN_PROGRESS


@pytest.mark.parametrize(
    "candidate",
    [
        "It is a rocket.",
        "Think ROCKETS!",
        "R-O-C-K-E-T",
        "",
        "   ",
        "x" * 201,
        None,
        {"hint": "nope"},
    ],
)
def test_bad_ai_hint_falls_back(candidate):
    state = make("ROCKET", wrong_guesses=2)
    out = rules.use_hint(state, candidate)
    assert out.main.result["source"] == "fixed"
    assert state.hint_text == "A test hint without the answer."


def test_good_ai_hint_is_used():
    state = make("ROCKET", wrong_guesses=2)
    out = rules.use_hint(state, "  It launches into space on fire.  ")
    assert out.main.result["source"] == "ai"
    assert state.hint_text == "It launches into space on fire."


def find_seed(word, wants_lock):
    for seed in range(500):
        state = make(word, seed=seed)
        out = rules.guess_letter(state, "Z", sabotage_probability=0.4)
        locked = any(e.action == "sabotage" for e in out.events)
        if locked == wants_lock:
            return seed
    raise AssertionError("no seed")


def test_sabotage_lock_lasts_one_move_and_is_recorded():
    seed = find_seed("ROCKET", True)
    state = make("ROCKET", seed=seed)
    out = rules.guess_letter(state, "Z", sabotage_probability=0.4)
    sab = [e for e in out.events if e.action == "sabotage"]
    assert len(sab) == 1
    locked = state.locked_letter
    assert locked and locked not in state.guessed_letters
    assert sab[0].result["locked_letter"] == locked
    snapshot = asdict(state)
    with pytest.raises(EngineError) as err:
        rules.guess_letter(state, locked, sabotage_probability=0)
    assert err.value.code == "letter_locked"
    assert err.value.status == 409
    assert asdict(state) == snapshot
    other = next(c for c in "ROCKETABDFGHIJ" if c not in state.guessed_letters and c != locked)
    rules.guess_letter(state, other, sabotage_probability=0)
    assert state.locked_letter is None
    rules.guess_letter(state, locked, sabotage_probability=0)


def test_sabotage_is_deterministic_for_seed():
    seed = find_seed("ROCKET", True)
    a = make("ROCKET", seed=seed)
    b = make("ROCKET", seed=seed)
    rules.guess_letter(a, "Z", 0.4)
    rules.guess_letter(b, "Z", 0.4)
    assert a.locked_letter == b.locked_letter


def test_sabotage_never_after_correct_and_never_blocks_word():
    state = make("ROCKET", seed=3)
    out = rules.guess_letter(state, "R", sabotage_probability=1.0)
    assert all(e.action != "sabotage" for e in out.events)
    state.locked_letter = "O"
    rules.guess_word(state, "ROCKET", sabotage_probability=1.0)
    assert state.status == rules.WON


def test_sabotage_probability_zero_never_locks():
    for seed in range(50):
        state = make(seed=seed)
        rules.guess_letter(state, "Z", sabotage_probability=0)
        assert state.locked_letter is None


def test_win_by_letters_and_score():
    state = make("COMET")
    for letter in "COME":
        no_sab(state, letter)
    no_sab(state, "Z")
    out = no_sab(state, "T")
    assert state.status == rules.WON
    assert out.main.result["status"] == rules.WON
    assert state.score == 100 * 5 + 50 * 1


def test_lose_when_lives_reach_zero():
    state = make("ROCKET")
    for letter in "ABDFGH":
        no_sab(state, letter)
    assert state.lives == 0
    assert state.status == rules.LOST
    assert state.score == 0


@pytest.mark.parametrize("action", ["letter", "word", "scan", "hint", "abandon"])
def test_actions_rejected_after_game_end(action):
    state = make("ROCKET", wrong_guesses=2)
    rules.guess_word(state, "ROCKET")
    calls = {
        "letter": lambda: rules.guess_letter(state, "A"),
        "word": lambda: rules.guess_word(state, "ROCKET"),
        "scan": lambda: rules.scan(state, "A"),
        "hint": lambda: rules.use_hint(state, None),
        "abandon": lambda: rules.abandon(state),
    }
    with pytest.raises(EngineError) as err:
        calls[action]()
    assert err.value.status == 409
    assert err.value.code == "game_over"


def test_abandon_sets_zero_score():
    state = make()
    rules.abandon(state)
    assert state.status == rules.ABANDONED
    assert state.score == 0


def test_station_index_formula_and_never_backwards():
    state = make("ABCDEFGHIJ")
    seen = []
    for letter in "ABCDEFGHI":
        no_sab(state, letter)
        seen.append(state.station_index)
        expected = min(int((len(rules.opened_letters(state)) / 10) * 5), 4)
        assert state.station_index == expected
        if len(seen) < 4:
            no_sab(state, chr(ord("Z") - len(seen)))
    assert seen == sorted(seen)
    assert seen[-1] == 4
    no_sab(state, "J")
    assert state.station_index == 5


def test_station_never_decreases_even_if_recomputed_lower():
    state = make("ROCKET", station_index=3)
    no_sab(state, "Z")
    assert state.station_index == 3


def test_score_formula_minimum_zero():
    assert rules.compute_score(0, 0, True) == 0
    assert rules.compute_score(6, 5, False) == 850
    assert rules.compute_score(1, 0, True) == 0


def test_secret_not_in_player_view_helpers():
    state = make("ROCKET")
    no_sab(state, "R")
    visible = {
        "pattern": rules.pattern(state),
        "correct": rules.correct_letters(state),
        "wrong": rules.wrong_letters(state),
        "category": state.category,
    }
    assert "ROCKET" not in json.dumps(visible).upper()


# ---------- countdown timer ----------

@pytest.mark.parametrize(
    "move",
    [
        lambda s, left: rules.guess_letter(s, "R", 0, seconds_left=left),
        lambda s, left: rules.guess_word(s, "ROCKET", 0, seconds_left=left),
        lambda s, left: rules.scan(s, "R", seconds_left=left),
        lambda s, left: rules.use_hint(s, None, seconds_left=left),
        lambda s, left: rules.abandon(s, seconds_left=left),
    ],
)
def test_expired_timer_loses_instead_of_applying_move(move):
    state = make("ROCKET", wrong_guesses=2)
    out = move(state, 0)
    assert [e.action for e in out.events] == ["timeout"]
    assert state.status == rules.LOST
    assert state.score == 0
    assert state.guessed_letters == []
    assert state.scan_used is False and state.hint_used is False


def test_time_left_gives_bonus_on_win():
    state = make("ROCKET")
    rules.guess_word(state, "ROCKET", 0, seconds_left=42.9)
    assert state.status == rules.WON
    assert state.score == 100 * 6 + 50 * 6 + 2 * 42


def test_no_timer_means_no_bonus_and_no_timeout():
    state = make("ROCKET")
    rules.guess_letter(state, "Z", 0, seconds_left=None)
    assert state.status == rules.IN_PROGRESS
    rules.guess_word(state, "ROCKET", 0, seconds_left=None)
    assert state.score == 100 * 5 + 50 * 6


def test_timeout_after_game_end_is_rejected():
    state = make("ROCKET")
    rules.guess_word(state, "ROCKET", 0)
    with pytest.raises(EngineError) as err:
        rules.timeout(state)
    assert err.value.code == "game_over"


def test_time_bonus_helper():
    assert rules.time_bonus(None) == 0
    assert rules.time_bonus(-5) == 0
    assert rules.time_bonus(10.99) == 20