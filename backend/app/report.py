"""Cost and speed report (developer tool, not part of the player installer).

    python -m app.report --runs 20          (asks before paying)
    python -m app.report --runs 20 --yes

Each game follows a fixed script against the real model:
  2 wrong letters  ->  Hint (the only paid model call)  ->  correct full-word guess.
So one game = 4 moves and 1 paid call. The model is timed and its tokens are counted by
app.hints.Meter. Results are written to reports/cost_report_<date>_<time>.md and .csv.
"""
from __future__ import annotations

import argparse
import csv
import random
import statistics
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .config import BACKEND_DIR, Settings
from .engine import rules
from .engine.words import WORDS
from .hints import CallRecord, Meter, make_provider

REPORTS_DIR = BACKEND_DIR.parent / "reports"
MOVES_PER_GAME = 4
PAID_CALLS_PER_GAME = 1


@dataclass
class GameResult:
    run: int
    word: str
    category: str
    moves: int
    calls: int
    failed_calls: int
    model_seconds: float
    input_tokens: int
    output_tokens: int
    hint_source: str
    cost_usd: float | None
    status: str
    retries: int = 0
    error: str = ""


def pct(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    k = max(0, min(len(ordered) - 1, round(p / 100 * (len(ordered) - 1))))
    return ordered[k]


def summary(values: list[float]) -> dict[str, float]:
    if not values:
        return {"avg": 0.0, "median": 0.0, "p95": 0.0, "max": 0.0}
    return {
        "avg": statistics.fmean(values),
        "median": statistics.median(values),
        "p95": pct(values, 95),
        "max": max(values),
    }


def call_cost(rec: CallRecord, settings: Settings) -> float | None:
    if not settings.openai_price_input_per_m or not settings.openai_price_output_per_m:
        return None
    return (
        rec.input_tokens * settings.openai_price_input_per_m
        + rec.output_tokens * settings.openai_price_output_per_m
    ) / 1_000_000


def play_one(run: int, settings: Settings, rng: random.Random) -> GameResult:
    entry = rng.choice(WORDS)
    meter = Meter()
    provider = make_provider(settings, meter)
    state = rules.new_game(entry, rng.getrandbits(62))
    wrong = [c for c in rules.ALPHABET if c not in entry.word]
    rng.shuffle(wrong)
    for letter in wrong[:2]:
        rules.guess_letter(state, letter, sabotage_probability=0)
    candidate = provider(state.secret_word, state.category)
    out = rules.use_hint(state, candidate)
    rules.guess_word(state, entry.word, sabotage_probability=0)

    seconds = sum(c.seconds for c in meter.calls)
    costs = [call_cost(c, settings) for c in meter.calls]
    cost = None if any(c is None for c in costs) else float(sum(c for c in costs if c is not None))
    return GameResult(
        run=run,
        word=entry.word,
        category=entry.category,
        moves=MOVES_PER_GAME,
        calls=len(meter.calls),
        failed_calls=sum(1 for c in meter.calls if not c.ok),
        model_seconds=seconds,
        input_tokens=sum(c.input_tokens for c in meter.calls),
        output_tokens=sum(c.output_tokens for c in meter.calls),
        hint_source=str(out.main.result.get("source")),
        cost_usd=cost,
        status=state.status,
        retries=sum(c.retries for c in meter.calls),
        error="; ".join(c.error for c in meter.calls if c.error),
    )


def fmt_money(value: float | None) -> str:
    return "n/a" if value is None else f"${value:.6f}"


def write_reports(results: list[GameResult], settings: Settings, started: datetime) -> tuple[Path, Path]:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = started.strftime("%Y-%m-%d_%H%M%S")
    md_path = REPORTS_DIR / f"cost_report_{stamp}.md"
    csv_path = REPORTS_DIR / f"cost_report_{stamp}.csv"

    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["run", "word", "category", "moves", "calls", "failed_calls", "retries", "model_seconds",
                         "input_tokens", "output_tokens", "hint_source", "cost_usd", "status", "error"])
        for r in results:
            writer.writerow([r.run, r.word, r.category, r.moves, r.calls, r.failed_calls, r.retries,
                             f"{r.model_seconds:.3f}", r.input_tokens, r.output_tokens, r.hint_source,
                             "" if r.cost_usd is None else f"{r.cost_usd:.8f}", r.status, r.error])

    game_lat = summary([r.model_seconds for r in results])
    call_lat = summary([r.model_seconds / r.calls for r in results if r.calls])
    priced = [r.cost_usd for r in results if r.cost_usd is not None]
    cost = summary(priced) if len(priced) == len(results) and priced else None
    n = len(results)
    ai_hints = sum(1 for r in results if r.hint_source == "ai")

    def row(name: str, s: dict[str, float], unit: str = "s") -> str:
        return f"| {name} | {s['avg']:.3f}{unit} | {s['median']:.3f}{unit} | {s['p95']:.3f}{unit} | {s['max']:.3f}{unit} |"

    lines = [
        "# Cost and speed report: Impostor Survival",
        "",
        f"- Date: {started.strftime('%Y-%m-%d %H:%M')}",
        f"- Model: `{settings.llm_model}` ({settings.llm_provider})",
        f"- Games: {n}",
        f"- Script per game: 2 wrong letters, 1 Hint, 1 correct word guess ({MOVES_PER_GAME} moves, "
        f"{PAID_CALLS_PER_GAME} paid model call)",
        f"- Prices (USD per million tokens): input {settings.openai_price_input_per_m or 'n/a'}, "
        f"output {settings.openai_price_output_per_m or 'n/a'}",
        "",
        "## Latency",
        "",
        "| Measure | Average | Median | 95th percentile | Max |",
        "|---|---|---|---|---|",
        row(f"Game ({MOVES_PER_GAME} moves, total model wait)", game_lat),
        row("Model move (Hint, what the player waits for)", game_lat),
        row("Model call (one request)", call_lat),
        "",
        "Letter, word, scan and abandon moves never call the model; they are answered by Python in milliseconds.",
        "",
        "## Tokens and calls",
        "",
        "| Measure | Per game (average) |",
        "|---|---|",
        f"| Model calls | {statistics.fmean([r.calls for r in results]):.2f} |",
        f"| Input tokens | {statistics.fmean([r.input_tokens for r in results]):.1f} |",
        f"| Output tokens | {statistics.fmean([r.output_tokens for r in results]):.1f} |",
        f"| Retries (classic parameters after a 400) | {sum(r.retries for r in results)} in total |",
        f"| Failed calls (fell back to the fixed hint) | {sum(r.failed_calls for r in results)} in total |",
        f"| AI hints accepted by the safety check | {ai_hints} of {n} |",
        "",
    ]
    errors = sorted({r.error for r in results if r.error})
    if errors:
        lines += ["## Errors", "", *[f"- {e}" for e in errors], ""]
    lines += [
        "## Cost: one game",
        "",
    ]
    if cost is None:
        lines += ["n/a: set OPENAI_PRICE_INPUT_PER_M and OPENAI_PRICE_OUTPUT_PER_M in backend/.env and run again.", ""]
    else:
        lines += [
            "| Average | Median | 95th percentile | Most expensive |",
            "|---|---|---|---|",
            f"| {fmt_money(cost['avg'])} | {fmt_money(cost['median'])} | {fmt_money(cost['p95'])} | {fmt_money(cost['max'])} |",
            "",
            f"- 100 games: {fmt_money(cost['avg'] * 100)}",
            f"- 1,000 games: {fmt_money(cost['avg'] * 1000)}",
            "",
        ]
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return md_path, csv_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Impostor Survival cost and speed report")
    parser.add_argument("--runs", type=int, default=20, help="number of games, 1 to 100 (default 20)")
    parser.add_argument("--yes", action="store_true", help="do not ask before paying")
    parser.add_argument("--seed", type=int, default=None, help="random seed for the word choice")
    args = parser.parse_args(argv)
    if not 1 <= args.runs <= 100:
        parser.error("--runs must be between 1 and 100")

    settings = Settings.from_env()
    if not settings.llm_api_key:
        print("No API key. Set LLM_API_KEY (or OPENAI_API_KEY) in backend/.env first.")
        return 2
    if not (settings.openai_price_input_per_m and settings.openai_price_output_per_m):
        print("Warning: OPENAI_PRICE_INPUT_PER_M / OPENAI_PRICE_OUTPUT_PER_M are not set; the cost table will say n/a.")

    paid = args.runs * PAID_CALLS_PER_GAME
    print(f"Model: {settings.llm_model}. About to play {args.runs} games = {paid} paid model calls.")
    if not args.yes:
        answer = input("Continue? (y/n) ").strip().lower()
        if answer not in ("y", "yes"):
            print("Cancelled.")
            return 1

    rng = random.Random(args.seed)
    started = datetime.now()
    results: list[GameResult] = []
    t0 = time.perf_counter()
    for run in range(1, args.runs + 1):
        result = play_one(run, settings, rng)
        results.append(result)
        print(f"  game {run:>3}/{args.runs}: {result.word:<10} model {result.model_seconds:.2f}s  "
              f"hint={result.hint_source}  cost={fmt_money(result.cost_usd)}"
              + (f"  ERROR: {result.error}" if result.error else ""))
        if run == 1 and result.failed_calls:
            print("  The first model call failed. Stop with Ctrl+C to fix it, or wait for the report.")
    md_path, csv_path = write_reports(results, settings, started)
    if all(r.failed_calls for r in results):
        print("\nEvery model call failed, so this report is NOT valid for submission.")
        print("Fix the error shown above (model name, key, credit) and run the report again.")
    print(f"Done in {time.perf_counter() - t0:.1f}s")
    print(f"Report: {md_path}")
    print(f"CSV:    {csv_path}")
    print("Copy both into submission/ as cost_report.md and cost_report.csv.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
