"""Airlock Escape rules. Pure Python: no web, database or AI code here.

Every rule of the game is decided in this module. The web layer loads a
GameState from the database, calls one of the move functions, and saves the
result. The AI may only supply candidate hint text, which is checked here.
"""
from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass, field
from typing import Any

from .words import WordEntry

MAX_LIVES = 6
WORD_GUESS_COST = 2
HINT_MIN_WRONG_GUESSES = 2
HINT_MAX_LENGTH = 200
SCAN_PENALTY = 100
POINTS_PER_LIFE = 100
POINTS_PER_UNOPENED_LETTER = 50
TIME_BONUS_PER_SECOND = 2
DEFAULT_TIME_LIMIT_SECONDS = 180
DEFAULT_SABOTAGE_PROBABILITY = 0.4

STATIONS: tuple[str, ...] = (
    "Cafeteria",
    "Reactor",
    "Electrical",
    "Navigation",
    "Airlock",
    "Escape Pod",
)
WIN_STATION = 5
LAST_ACTIVE_STATION = 4

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

IN_PROGRESS = "in_progress"
WON = "won"
LOST = "lost"
ABANDONED = "abandoned"
FINISHED_STATUSES = (WON, LOST, ABANDONED)

_LETTERS_ONLY = re.compile(r"^[A-Z]+$")


class EngineError(Exception):
    """A move that breaks the rules. It never changes the game state."""

    def __init__(self, code: str, message: str, status: int = 409) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


@dataclass
class GameState:
    secret_word: str
    category: str
    fixed_hint: str
    lives: int = MAX_LIVES
    max_lives: int = MAX_LIVES
    guessed_letters: list[str] = field(default_factory=list)
    wrong_guesses: int = 0
    scan_used: bool = False
    scan_letter: str | None = None
    hint_used: bool = False
    hint_text: str | None = None
    locked_letter: str | None = None
    station_index: int = 0
    rng_seed: int = 0
    move_count: int = 0
    status: str = IN_PROGRESS
    score: int = 0


@dataclass
class Event:
    action: str
    input: str
    result: dict[str, Any]


@dataclass
class MoveOutcome:
    events: list[Event]

    @property
    def main(self) -> Event:
        return self.events[0]


def new_game(entry: WordEntry, rng_seed: int) -> GameState:
    return GameState(
        secret_word=entry.word.upper(),
        category=entry.category,
        fixed_hint=entry.hint,
        rng_seed=rng_seed,
    )


def unique_letters(state: GameState) -> set[str]:
    return set(state.secret_word)


def opened_letters(state: GameState) -> set[str]:
    return unique_letters(state) & set(state.guessed_letters)


def unopened_letters(state: GameState) -> set[str]:
    return unique_letters(state) - set(state.guessed_letters)


def progress(state: GameState) -> float:
    total = len(unique_letters(state))
    return len(opened_letters(state)) / total if total else 0.0


def station_for(state: GameState) -> int:
    if state.status == WON:
        return WIN_STATION
    return min(math.floor(progress(state) * 5), LAST_ACTIVE_STATION)


def pattern(state: GameState) -> list[str | None]:
    """The board as the player may see it: opened letters, None for blanks."""
    opened = set(state.guessed_letters)
    return [c if c in opened else None for c in state.secret_word]


def correct_letters(state: GameState) -> list[str]:
    return [c for c in state.guessed_letters if c in state.secret_word]


def wrong_letters(state: GameState) -> list[str]:
    return [c for c in state.guessed_letters if c not in state.secret_word]


def time_bonus(seconds_left: float | None) -> int:
    if seconds_left is None:
        return 0
    return TIME_BONUS_PER_SECOND * int(max(0.0, seconds_left))


def compute_score(
    lives_left: int,
    unopened_before: int,
    scan_used: bool,
    seconds_left: float | None = None,
) -> int:
    score = (
        POINTS_PER_LIFE * lives_left
        + POINTS_PER_UNOPENED_LETTER * unopened_before
        - SCAN_PENALTY * (1 if scan_used else 0)
        + time_bonus(seconds_left)
    )
    return max(0, score)


def is_expired(seconds_left: float | None) -> bool:
    """True when the mission has a countdown and it has run out."""
    return seconds_left is not None and seconds_left <= 0


def hint_status(state: GameState) -> tuple[bool, str | None]:
    """Whether Hint may be used now, and the error code if not."""
    if state.status != IN_PROGRESS:
        return False, "game_over"
    if state.hint_used:
        return False, "hint_used"
    if state.wrong_guesses < HINT_MIN_WRONG_GUESSES:
        return False, "hint_locked"
    return True, None


def scan_status(state: GameState) -> tuple[bool, str | None]:
    if state.status != IN_PROGRESS:
        return False, "game_over"
    if state.scan_used:
        return False, "scan_used"
    return True, None


def is_safe_hint(text: Any, secret_word: str) -> bool:
    """Code-side check of AI hint text. The AI never decides anything else."""
    if not isinstance(text, str):
        return False
    cleaned = text.strip()
    if not cleaned or len(cleaned) > HINT_MAX_LENGTH:
        return False
    secret = secret_word.lower()
    lowered = cleaned.lower()
    if secret in lowered:
        return False
    if secret in re.sub(r"[^a-z]", "", lowered):
        return False
    return True


def normalize_letter(raw: Any) -> str:
    if not isinstance(raw, str):
        raise EngineError("invalid_letter", "Send exactly one letter A-Z.", 422)
    letter = raw.strip().upper()
    if len(letter) != 1 or letter not in ALPHABET:
        raise EngineError("invalid_letter", "Send exactly one letter A-Z.", 422)
    return letter


def normalize_word(raw: Any) -> str:
    if not isinstance(raw, str):
        raise EngineError("invalid_word", "A word guess may only use letters A-Z.", 422)
    word = raw.strip().upper()
    if not word or not _LETTERS_ONLY.match(word):
        raise EngineError("invalid_word", "A word guess may only use letters A-Z.", 422)
    return word


def _require_active(state: GameState) -> None:
    if state.status != IN_PROGRESS:
        raise EngineError("game_over", "This game has already ended.", 409)


def _complete_valid_move(state: GameState) -> None:
    state.move_count += 1
    state.locked_letter = None


def _update_station(state: GameState) -> None:
    state.station_index = max(state.station_index, station_for(state))


def _win(state: GameState, unopened_before: int, seconds_left: float | None = None) -> None:
    state.status = WON
    state.station_index = WIN_STATION
    state.score = compute_score(state.lives, unopened_before, state.scan_used, seconds_left)


def _lose(state: GameState) -> None:
    state.status = LOST
    state.score = 0


def _lose_lives(state: GameState, amount: int) -> int:
    before = state.lives
    state.lives = max(0, state.lives - amount)
    return before - state.lives


def _maybe_sabotage(state: GameState, probability: float) -> Event | None:
    if state.status != IN_PROGRESS or probability <= 0:
        return None
    rng = random.Random(f"{state.rng_seed}:{state.move_count}")
    roll = rng.random()
    if roll >= probability:
        return None
    candidates = [c for c in ALPHABET if c not in state.guessed_letters]
    if not candidates:
        return None
    letter = rng.choice(candidates)
    state.locked_letter = letter
    return Event("sabotage", letter, {"locked_letter": letter})


def timeout(state: GameState) -> MoveOutcome:
    """The countdown ran out: the airlock opens and the mission is lost."""
    _require_active(state)
    _complete_valid_move(state)
    _lose(state)
    return MoveOutcome([Event("timeout", "", {"status": LOST, "lives": state.lives})])


def guess_letter(
    state: GameState,
    raw: Any,
    sabotage_probability: float = DEFAULT_SABOTAGE_PROBABILITY,
    seconds_left: float | None = None,
) -> MoveOutcome:
    _require_active(state)
    if is_expired(seconds_left):
        return timeout(state)
    letter = normalize_letter(raw)
    if letter in state.guessed_letters:
        raise EngineError("letter_already_guessed", "That letter was already guessed.", 409)
    if letter == state.locked_letter:
        raise EngineError("letter_locked", "That letter is locked by sabotage.", 409)

    unopened_before = len(unopened_letters(state))
    state.guessed_letters.append(letter)
    _complete_valid_move(state)

    correct = letter in state.secret_word
    life_cost = 0
    if correct:
        positions = [i for i, c in enumerate(state.secret_word) if c == letter]
        if not unopened_letters(state):
            _win(state, unopened_before, seconds_left)
    else:
        positions = []
        state.wrong_guesses += 1
        life_cost = _lose_lives(state, 1)
        if state.lives == 0:
            _lose(state)
    _update_station(state)

    events = [
        Event(
            "letter",
            letter,
            {
                "correct": correct,
                "positions": positions,
                "life_cost": life_cost,
                "lives": state.lives,
                "station_index": state.station_index,
                "status": state.status,
            },
        )
    ]
    if not correct:
        sabotage = _maybe_sabotage(state, sabotage_probability)
        if sabotage:
            events.append(sabotage)
    return MoveOutcome(events)


def guess_word(
    state: GameState,
    raw: Any,
    sabotage_probability: float = DEFAULT_SABOTAGE_PROBABILITY,
    seconds_left: float | None = None,
) -> MoveOutcome:
    _require_active(state)
    if is_expired(seconds_left):
        return timeout(state)
    word = normalize_word(raw)
    if len(word) != len(state.secret_word):
        raise EngineError(
            "word_length_mismatch",
            f"The word has {len(state.secret_word)} letters.",
            422,
        )

    unopened_before = len(unopened_letters(state))
    _complete_valid_move(state)
    correct = word == state.secret_word
    life_cost = 0
    if correct:
        _win(state, unopened_before, seconds_left)
    else:
        state.wrong_guesses += 1
        life_cost = _lose_lives(state, WORD_GUESS_COST)
        if state.lives == 0:
            _lose(state)
    _update_station(state)

    events = [
        Event(
            "word",
            word,
            {
                "correct": correct,
                "life_cost": life_cost,
                "lives": state.lives,
                "station_index": state.station_index,
                "status": state.status,
            },
        )
    ]
    if not correct:
        sabotage = _maybe_sabotage(state, sabotage_probability)
        if sabotage:
            events.append(sabotage)
    return MoveOutcome(events)


def scan(state: GameState, raw: Any, seconds_left: float | None = None) -> MoveOutcome:
    _require_active(state)
    if is_expired(seconds_left):
        return timeout(state)
    ok, code = scan_status(state)
    if not ok:
        raise EngineError(code or "scan_used", "Scan was already used in this game.", 409)
    letter = normalize_letter(raw)
    if letter in state.guessed_letters:
        raise EngineError("letter_already_guessed", "Scan a letter you have not guessed yet.", 409)
    count = state.secret_word.count(letter)
    state.scan_used = True
    state.scan_letter = letter
    _complete_valid_move(state)
    return MoveOutcome(
        [Event("scan", letter, {"letter": letter, "count": count, "score_penalty": SCAN_PENALTY})]
    )


def use_hint(state: GameState, candidate: Any = None, seconds_left: float | None = None) -> MoveOutcome:
    """Use the one hint. `candidate` is optional AI text; code checks it."""
    _require_active(state)
    if is_expired(seconds_left):
        return timeout(state)
    ok, code = hint_status(state)
    if not ok:
        if code == "hint_used":
            raise EngineError("hint_used", "The hint was already used in this game.", 409)
        raise EngineError(
            "hint_locked",
            f"The hint unlocks after {HINT_MIN_WRONG_GUESSES} wrong guesses.",
            409,
        )
    if is_safe_hint(candidate, state.secret_word):
        text = str(candidate).strip()
        source = "ai"
    else:
        text = state.fixed_hint
        source = "fixed"
    life_cost = 1 if state.lives > 1 else 0
    state.lives -= life_cost
    state.hint_used = True
    state.hint_text = text
    _complete_valid_move(state)
    return MoveOutcome(
        [Event("hint", "", {"text": text, "source": source, "life_cost": life_cost, "lives": state.lives})]
    )


def abandon(state: GameState, seconds_left: float | None = None) -> MoveOutcome:
    _require_active(state)
    if is_expired(seconds_left):
        return timeout(state)
    state.status = ABANDONED
    state.score = 0
    _complete_valid_move(state)
    return MoveOutcome([Event("abandon", "", {"status": ABANDONED})])
