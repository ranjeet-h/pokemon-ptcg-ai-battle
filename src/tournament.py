"""Play every bot version against every earlier one, over a set of decks.

Each pairing plays mirror games (both sides hold the same deck), the games shared equally
between the decks, so only the bots differ. Holm's correction is applied across pairings.

    python -m src.tournament --config configs/ladder.json --out results/ladder.json
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
from pathlib import Path

from . import decks
from .arena import one_game, summarise
from .stats import holm


def run(versions: list[dict], deck_names: list[str], games: int, seed: int, workers: int,
        against: str = "all", log=print) -> list[dict]:
    """``against``: "all" earlier versions, or only the "previous" one."""
    lists = {n: decks.load(n) for n in deck_names}
    results = []
    with mp.get_context("spawn").Pool(workers, maxtasksperchild=1000) as pool:
        for i, new in enumerate(versions):
            for old in versions[:i] if against == "all" else versions[i - 1:i]:
                per_deck = {}
                rows = []
                each = max(4, games // len(lists) // 4 * 4)
                for d, (name, cards) in enumerate(lists.items()):
                    jobs = [(g, new["spec"], old["spec"], cards, cards, seed * 97 + d) for g in range(each)]
                    part = pool.map(one_game, jobs, chunksize=max(1, len(jobs) // (workers * 8)))
                    per_deck[name] = summarise(part)["win_rate"]
                    rows += part
                res = {"a": new["name"], "b": old["name"], "per_deck": per_deck, **summarise(rows)}
                log(f"{res['a']:>28} vs {res['b']:<28} {100 * res['win_rate']:5.1f}% "
                    f"[{100 * res['ci95'][0]:.1f}, {100 * res['ci95'][1]:.1f}] n={res['games']} "
                    f"errors {res['errors_a']}/{res['errors_b']}")
                results.append(res)
    for res, rejected in zip(results, holm([r["p_value"] for r in results]), strict=True):
        res["significant_after_holm"] = rejected
    return results


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", type=Path, default=Path("configs/ladder.json"))
    p.add_argument("--out", type=Path, default=Path("results/ladder.json"))
    p.add_argument("--games", type=int, default=None)
    p.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 4))
    args = p.parse_args()
    cfg = json.loads(args.config.read_text())
    games = args.games or cfg["games"]
    results = run(cfg["versions"], cfg["decks"], games, cfg.get("seed", 0), args.workers,
                  cfg.get("against", "all"), log=lambda s: print(s, flush=True))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({"config": cfg, "games_per_pairing": games, "results": results}, indent=1) + "\n")


if __name__ == "__main__":
    main()
