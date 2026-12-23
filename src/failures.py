"""Where does a bot lose, and where does its search overrule the simple bot?

    python -m src.failures --a search:horizon=game --b heuristic --decks h4,h5,h7 --games 1200
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
from collections import Counter
from pathlib import Path

from . import decks
from .arena import one_game, summarise

REASONS = {1: "opponent took all prizes", 2: "ran out of cards to draw", 3: "no Pokemon left in play",
           4: "card effect"}


def describe(rows: list[dict]) -> dict:
    """Break down the games of player A into wins and losses."""
    out = {}
    for label, score in (("wins", 1), ("losses", 0)):
        part = [r for r in rows if r["score"] == score]
        if not part:
            continue
        turns = sorted(r["turns"] for r in part)
        out[label] = {
            "games": len(part),
            "how_it_ended": {REASONS.get(k, str(k)): round(v / len(part), 3)
                             for k, v in Counter(r["reason"] for r in part).most_common()},
            "median_turns": turns[len(turns) // 2],
            "short_games": round(sum(t <= 6 for t in turns) / len(turns), 3),
            "a_went_first": round(sum(r["a_first"] for r in part) / len(part), 3),
            "mean_prizes_taken_a": round(sum(r["prizes_taken_a"] for r in part) / len(part), 2),
            "mean_prizes_taken_b": round(sum(r["prizes_taken_b"] for r in part) / len(part), 2),
        }
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--a", required=True)
    p.add_argument("--b", required=True)
    p.add_argument("--decks", default="ref")
    p.add_argument("--games", type=int, default=1200)
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 4))
    p.add_argument("--out", type=Path, default=Path("results/failures.json"))
    args = p.parse_args()
    names = args.decks.split(",")
    each = max(4, args.games // len(names) // 4 * 4)
    report: dict = {"a": args.a, "b": args.b, "decks": {}}
    everything: list[dict] = []
    with mp.get_context("spawn").Pool(args.workers, maxtasksperchild=500) as pool:
        for d, name in enumerate(names):
            cards = decks.load(name)
            jobs = [(i, args.a, args.b, cards, cards, args.seed * 97 + d) for i in range(each)]
            rows = pool.map(one_game, jobs, chunksize=1)
            everything += rows
            report["decks"][name] = {**summarise(rows), "breakdown": describe(rows)}
    total = summarise(everything)
    report["all"] = {**total, "breakdown": describe(everything)}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report["all"], indent=1))


if __name__ == "__main__":
    main()
