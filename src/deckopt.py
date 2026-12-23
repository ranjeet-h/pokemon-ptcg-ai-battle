"""Evolve a deck by self-play: keep the best, mutate, repeat.

The pilot for both sides is the same bot, so only the decks differ. Fitness is the mean
score against a set of opponent decks.

    python -m src.deckopt --etype 2 --name fire --generations 40
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from . import deckbuild, decks
from .engine import ROOT
from .pool import Evaluator


def jobs_for(deck: list[int], foes: list[list[int]], games: int, pilot, seed: int) -> list[tuple]:
    return [(i, pilot, pilot, deck, foes[(i // 4) % len(foes)], seed) for i in range(games)]


def evolve(start: list[list[int]], foes: list[list[int]], generations: int, evaluator: Evaluator,
           pilot="heuristic", population: int = 12, children: int = 36, games: int = 240,
           seed: int = 0, log=print) -> tuple[list[int], list[dict]]:
    rng = random.Random(seed)
    pop = list(start)
    while len(pop) < population:
        pop.append(deckbuild.mutate(rng.choice(start), rng, max_swaps=6))
    history = []
    for gen in range(generations):
        cands = pop + [deckbuild.mutate(rng.choice(pop), rng) for _ in range(children)]
        # parents are re-measured every generation, so a lucky score cannot survive
        fit, errors = evaluator.scores([jobs_for(d, foes, games, pilot, seed * 1000 + gen) for d in cands])
        order = sorted(range(len(cands)), key=lambda i: -fit[i])
        pop = [cands[i] for i in order[:population]]
        history.append({"generation": gen, "best": round(fit[order[0]], 4),
                        "kept_mean": round(sum(fit[i] for i in order[:population]) / population, 4),
                        "errors": errors, "cut_off": evaluator.cut_off})
        if gen % 5 == 0 or gen == generations - 1:
            log(json.dumps(history[-1]))
    # final pick on many fresh games
    fit, _ = evaluator.scores([jobs_for(d, foes, games * 10, pilot, seed * 1000 + 999_983) for d in pop])
    best = max(range(len(pop)), key=fit.__getitem__)
    history.append({"generation": "final", "best": round(fit[best], 4)})
    return pop[best], history


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--etype", type=int, required=True, help="basic energy type 1-8")
    p.add_argument("--name", required=True)
    p.add_argument("--generations", type=int, default=40)
    p.add_argument("--foes", default="ref", help="comma-separated deck names")
    p.add_argument("--start", default="", help="comma-separated deck names to seed the population")
    p.add_argument("--pilot", default="heuristic")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--workers", type=int, default=None)
    args = p.parse_args()
    rng = random.Random(args.seed)
    start = [decks.load(n) for n in args.start.split(",") if n]
    start += [deckbuild.random_deck(args.etype, rng) for _ in range(12 - len(start))]
    foes = [decks.load(n) for n in args.foes.split(",")]
    evaluator = Evaluator(args.workers)
    best, history = evolve(start, foes, args.generations, evaluator, pilot=args.pilot, seed=args.seed)
    evaluator.close()
    print("saved", decks.save(args.name, best), history[-1])
    out = Path(ROOT / "results/decks" / f"{args.name}.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"name": args.name, "etype": args.etype, "foes": args.foes,
                               "pilot": args.pilot, "history": history}, indent=1) + "\n")


if __name__ == "__main__":
    main()
