"""Deck against deck, with the same pilot on both sides: which deck should we play?

    python -m src.deckmatch --decks ref,e2_r2,e3_r2 --pilot heuristic --games 2000
"""

from __future__ import annotations

import argparse
import itertools
import json
import multiprocessing as mp
import os
from pathlib import Path

from . import decks
from .arena import one_game, summarise


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--decks", required=True, help="comma-separated deck names")
    p.add_argument("--pilot", default="heuristic")
    p.add_argument("--games", type=int, default=2000, help="games per pair of decks")
    p.add_argument("--seed", type=int, default=5)
    p.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 4))
    p.add_argument("--out", type=Path, default=Path("results/deckmatch.json"))
    args = p.parse_args()
    names = args.decks.split(",")
    lists = {n: decks.load(n) for n in names}
    score = {n: {} for n in names}
    errors = 0
    with mp.get_context("spawn").Pool(args.workers, maxtasksperchild=1000) as pool:
        for k, (a, b) in enumerate(itertools.combinations(names, 2)):
            jobs = [(g, args.pilot, args.pilot, lists[a], lists[b], args.seed * 997 + k)
                    for g in range(args.games // 4 * 4)]
            res = summarise(pool.map(one_game, jobs, chunksize=max(1, len(jobs) // (args.workers * 8))))
            score[a][b], score[b][a] = res["win_rate"], 1 - res["win_rate"]
            errors += res["errors_a"] + res["errors_b"]
    mean = {n: sum(score[n].values()) / len(score[n]) for n in names}
    worst = {n: min(score[n].values()) for n in names}
    for n in sorted(names, key=mean.get, reverse=True):
        print(f"{n:>8}: mean {100 * mean[n]:5.1f}%  worst match-up {100 * worst[n]:5.1f}%")
    print(f"errors {errors}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({"pilot": args.pilot, "games_per_pair": args.games, "mean": mean,
                                    "worst": worst, "score": score, "errors": errors}, indent=1) + "\n")


if __name__ == "__main__":
    main()
