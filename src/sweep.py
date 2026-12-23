"""Ablations: change one setting at a time and measure it against a fixed opponent.

    python -m src.sweep --config configs/ablations.json --out results/ablations.json
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
from pathlib import Path

from . import decks
from .arena import one_game, summarise


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--games", type=int, default=None)
    p.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 4))
    args = p.parse_args()
    cfg = json.loads(args.config.read_text())
    games = args.games or cfg["games"]
    lists = [decks.load(n) for n in cfg["decks"]]
    results = []
    with mp.get_context("spawn").Pool(args.workers, maxtasksperchild=1000) as pool:
        for row in cfg["rows"]:
            jobs = []
            each = max(4, games // len(lists) // 4 * 4)
            for d, cards in enumerate(lists):
                jobs += [(g, row["spec"], cfg["against"], cards, cards, cfg.get("seed", 0) * 97 + d)
                         for g in range(each)]
            rows = pool.map(one_game, jobs, chunksize=max(1, len(jobs) // (args.workers * 8)))
            res = {"label": row["label"], "a": row["spec"], "b_name": cfg["against_name"], **summarise(rows)}
            print(f"{row['label']:>32}: {100 * res['win_rate']:5.1f}% [{100 * res['ci95'][0]:.1f}, "
                  f"{100 * res['ci95'][1]:.1f}] n={res['games']} s/game {res['seconds_per_game'][0]:.3f} "
                  f"errors {res['errors_a']}", flush=True)
            results.append(res)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(results, indent=1) + "\n")


if __name__ == "__main__":
    main()
