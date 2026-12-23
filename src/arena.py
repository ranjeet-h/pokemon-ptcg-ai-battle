"""Play many games between two bots and report a win rate with a confidence interval.

Seats and the right to choose who goes first rotate in blocks of four games, so neither
bot gets an edge from them. ``--seed`` fixes the bots' random numbers; the simulator's
shuffles and coin flips cannot be seeded, so results are compared statistically.

    python -m src.arena --a heuristic --b rules --games 1000
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import sys
import time
from collections import Counter
from pathlib import Path

from . import engine
from .stats import p_value_vs_half, wilson

engine.setup()

from bots import registry

from . import decks
from .play import play


def one_game(job: tuple) -> dict:
    index, spec_a, spec_b, deck_a, deck_b, seed = job
    seat, reverse = index % 2, bool(index // 2 % 2)  # seat = which player A is
    bots = [registry.make(spec_a, deck_a, seed=seed * 1_000_003 + index * 2),
            registry.make(spec_b, deck_b, seed=seed * 1_000_003 + index * 2 + 1)]
    order = [0, 1] if seat == 0 else [1, 0]
    game = play([bots[i] for i in order], [bots[i].deck for i in order], reverse)
    a = seat
    out = {
        "index": index,
        "score": 0.5 if game.winner == 2 else float(game.winner == a),
        "a_first": game.first == a,
        "turns": game.turns,
        "reason": game.reason,
        "error_by": "" if game.error_side < 0 else ("a" if game.error_side == a else "b"),
        "error": game.error,
        "seconds_a": game.seconds[a],
        "seconds_b": game.seconds[1 - a],
        "slowest_a": game.slowest[a],
        "slowest_b": game.slowest[1 - a],
        "decisions_a": game.decisions[a],
        "prizes_taken_a": 6 - game.prizes_left[a],
        "prizes_taken_b": 6 - game.prizes_left[1 - a],
    }
    for key, bot in (("search_a", bots[0]), ("search_b", bots[1])):
        if hasattr(bot, "stats"):
            out[key] = dict(bot.stats)
    return out


def summarise(rows: list[dict]) -> dict:
    n = len(rows)
    score = sum(r["score"] for r in rows)
    lo, hi = wilson(score, n)
    wins = sum(r["score"] == 1 for r in rows)
    draws = sum(r["score"] == 0.5 for r in rows)

    def rate(sel: list[dict]) -> float | None:
        return round(sum(r["score"] for r in sel) / len(sel), 4) if sel else None

    summary = {
        "games": n,
        "wins": wins,
        "losses": n - wins - draws,
        "draws": draws,
        "win_rate": round(score / n, 4),
        "ci95": [round(lo, 4), round(hi, 4)],
        "p_value": p_value_vs_half(score, n),
        "win_rate_going_first": rate([r for r in rows if r["a_first"]]),
        "win_rate_going_second": rate([r for r in rows if not r["a_first"]]),
        "mean_turns": round(sum(r["turns"] for r in rows) / n, 2),
        "mean_prizes_taken": [round(sum(r[k] for r in rows) / n, 2) for k in ("prizes_taken_a", "prizes_taken_b")],
        "end_reasons_when_a_loses": dict(Counter(str(r["reason"]) for r in rows if r["score"] == 0)),
        "errors_a": sum(r["error_by"] == "a" for r in rows),
        "errors_b": sum(r["error_by"] == "b" for r in rows),
        "error_kinds": dict(Counter(r["error"][:80] for r in rows if r["error"])),
        "seconds_per_game": [round(sum(r[k] for r in rows) / n, 4) for k in ("seconds_a", "seconds_b")],
        "slowest_decision": [round(max(r[k] for r in rows), 3) for k in ("slowest_a", "slowest_b")],
    }
    for key in ("search_a", "search_b"):
        if key in rows[0]:
            total: Counter = Counter()
            for r in rows:
                total.update(r.get(key, {}))
            summary[key] = dict(total)
    return summary


def match(spec_a: str, spec_b: str, games: int = 400, deck_a: str = "ref", deck_b: str | None = None,
          seed: int = 0, workers: int | None = None, progress: bool = False) -> dict:
    cards_a, cards_b = decks.load(deck_a), decks.load(deck_b or deck_a)
    games = max(4, games - games % 4)  # complete blocks keep seats and first choice balanced
    jobs = [(i, spec_a, spec_b, cards_a, cards_b, seed) for i in range(games)]
    workers = workers or max(1, (os.cpu_count() or 2) - 2)
    start = time.time()
    rows: list[dict] = []
    if workers == 1:
        rows = [one_game(j) for j in jobs]
    else:
        with mp.get_context("spawn").Pool(workers, maxtasksperchild=500) as pool:
            for row in pool.imap_unordered(one_game, jobs, chunksize=1):
                rows.append(row)
                if progress and len(rows) % max(1, games // 10) == 0:
                    print(f"  {len(rows)}/{games}", file=sys.stderr, flush=True)
    rows.sort(key=lambda r: r["index"])
    return {"a": spec_a, "b": spec_b, "deck_a": deck_a, "deck_b": deck_b or deck_a, "seed": seed,
            "wall_seconds": round(time.time() - start, 1), **summarise(rows)}


def show(res: dict) -> str:
    lo, hi = res["ci95"]
    return (f"{res['a']} [{res['deck_a']}] vs {res['b']} [{res['deck_b']}]: "
            f"{100 * res['win_rate']:.1f}% (95% CI {100 * lo:.1f}-{100 * hi:.1f}), "
            f"{res['games']} games, errors {res['errors_a']}/{res['errors_b']}, "
            f"s/game {res['seconds_per_game']}, {res['wall_seconds']}s wall")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--a", required=True, help="bot spec, e.g. search:n_det=8")
    p.add_argument("--b", required=True)
    p.add_argument("--games", type=int, default=400)
    p.add_argument("--deck-a", default="ref")
    p.add_argument("--deck-b", default=None, help="defaults to deck A")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--workers", type=int, default=None)
    p.add_argument("--out", type=Path, help="write the summary as JSON")
    args = p.parse_args()
    res = match(args.a, args.b, args.games, args.deck_a, args.deck_b, args.seed, args.workers, progress=True)
    print(show(res))
    print(json.dumps(res, indent=1))
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(res, indent=1) + "\n")


if __name__ == "__main__":
    main()
