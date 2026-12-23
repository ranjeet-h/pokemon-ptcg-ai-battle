"""Tune the heuristic's weights by self-play with the cross-entropy method.

Sample weight vectors around the current mean, play each against the opponents on the
training decks, and move the mean towards the best fifth. Every candidate in a generation
plays the same schedule of seats and decks.

    python -m src.tune --decks ref,fire --generations 30 --out models/weights.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from . import decks, engine
from .pool import Evaluator

engine.setup()

from bots.heuristic_bot import WEIGHTS

NAMES = [n for n in WEIGHTS if n != "attack_self_deck"]


def jobs_for(weights: dict, foes: list, deck_lists: list, games: int, seed: int) -> list[tuple]:
    """Mirror games (same deck both sides), rotating over decks and opponent bots."""
    out = []
    for i in range(games):
        block = i // 4
        deck = deck_lists[block % len(deck_lists)]
        foe = foes[(block // len(deck_lists)) % len(foes)]
        out.append((i, ("heuristic", {"weights": weights}), foe, deck, deck, seed))
    return out


def tune(deck_lists, generations: int, evaluator: Evaluator, population: int = 48, games: int = 480,
         seed: int = 0, start: dict | None = None, log=print) -> tuple[dict, list[dict]]:
    rng = np.random.default_rng(seed)
    mean = np.array([(start or WEIGHTS)[n] for n in NAMES], dtype=float)
    std = np.maximum(np.abs(mean) * 0.6, 12.0)
    elite_n = max(4, population // 5)
    history = []
    foes = ["rules", "heuristic"]
    previous = None
    for gen in range(generations):
        pool = rng.normal(mean, std, size=(population, len(NAMES)))
        cands = [dict(zip(NAMES, map(float, row), strict=True)) for row in pool]
        current = dict(zip(NAMES, map(float, mean), strict=True))
        opponents = foes + ([("heuristic", {"weights": previous})] if previous else [])
        fit, errors = evaluator.scores(
            [jobs_for(c, opponents, deck_lists, games, seed * 1000 + gen) for c in [*cands, current]])
        elite = np.argsort(fit[:-1])[::-1][:elite_n]
        mean = pool[elite].mean(axis=0)
        std = pool[elite].std(axis=0) + max(0.5, 6.0 * (1 - gen / generations))
        history.append({"generation": gen, "mean_weights_score": round(fit[-1], 4),
                        "best": round(float(max(fit[:-1])), 4), "errors": errors})
        if gen % 10 == 9:
            previous = dict(zip(NAMES, map(float, mean), strict=True))
        if gen % 5 == 0 or gen == generations - 1:
            log(json.dumps(history[-1]))
    return {n: round(float(v), 3) for n, v in zip(NAMES, mean, strict=True)}, history


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--decks", default="ref")
    p.add_argument("--generations", type=int, default=30)
    p.add_argument("--population", type=int, default=48)
    p.add_argument("--games", type=int, default=480)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--start", type=Path)
    p.add_argument("--out", type=Path, default=Path("models/weights.json"))
    p.add_argument("--workers", type=int, default=None)
    args = p.parse_args()
    evaluator = Evaluator(args.workers)
    start = json.loads(args.start.read_text()) if args.start else None
    weights, history = tune([decks.load(n) for n in args.decks.split(",")], args.generations, evaluator,
                            args.population, args.games, args.seed, start)
    evaluator.close()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(weights, indent=1) + "\n")
    log = engine.ROOT / "results/tuning" / f"{args.out.stem}.json"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(json.dumps({"decks": args.decks, "history": history}, indent=1) + "\n")


if __name__ == "__main__":
    main()
