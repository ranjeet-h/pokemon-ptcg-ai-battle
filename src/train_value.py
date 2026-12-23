"""Learn the position value from self-play with logistic regression.

Positions are taken at main-menu decisions, seen by the player to move, and labelled with
that player's final result. Train and test sets are split by game.

    python -m src.train_value --decks ref,fire --games 40000 --out models/value.json
"""

from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import os
import random
from pathlib import Path

import numpy as np

from . import decks, engine
from .play import play

engine.setup()

from bots import registry
from bots.value import FEATURES, HAND_WEIGHTS, features

MAIN = 0


def collect(job: tuple) -> tuple[list, list]:
    index, spec, deck, seed, keep = job
    rng = random.Random(seed)
    agents = [registry.make(spec, deck, seed=seed * 2 + s) for s in (0, 1)]
    seen: list[tuple[int, list[float]]] = []

    def record(obs: dict) -> None:
        if obs["select"]["context"] == MAIN and rng.random() < keep:
            seen.append((obs["current"]["yourIndex"], features(obs["current"], obs["current"]["yourIndex"])))

    game = play(agents, [deck, deck], reverse=bool(index % 2), on_decision=record)
    if game.error:
        return [], []
    return ([f for _, f in seen],
            [0.5 if game.winner == 2 else float(side == game.winner) for side, _ in seen])


def fit(x: np.ndarray, y: np.ndarray, l2: float = 1.0, steps: int = 25) -> np.ndarray:
    """Newton's method for L2-regularised logistic regression (the bias is not penalised)."""
    w = np.zeros(x.shape[1])
    penalty = np.full(x.shape[1], l2)
    penalty[0] = 0.0
    for _ in range(steps):
        p = 1 / (1 + np.exp(-np.clip(x @ w, -30, 30)))
        grad = x.T @ (p - y) + penalty * w
        hess = (x * (p * (1 - p))[:, None]).T @ x + np.diag(penalty + 1e-8)
        delta = np.linalg.solve(hess, grad)
        w -= delta
        if np.abs(delta).max() < 1e-8:
            break
    return w


def scores(x: np.ndarray, y: np.ndarray, w: np.ndarray) -> dict:
    p = np.clip(1 / (1 + np.exp(-np.clip(x @ w, -30, 30))), 1e-9, 1 - 1e-9)
    return {"log_loss": round(float(-(y * np.log(p) + (1 - y) * np.log(1 - p)).mean()), 4),
            "accuracy": round(float(((p > 0.5) == (y > 0.5)).mean()), 4)}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--decks", default="ref")
    p.add_argument("--games", type=int, default=40000)
    p.add_argument("--pilot", default="heuristic")
    p.add_argument("--out", type=Path, default=Path("models/value.json"))
    p.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 4))
    p.add_argument("--keep", type=float, default=0.3, help="share of positions kept from each game")
    args = p.parse_args()
    lists = [decks.load(n) for n in args.decks.split(",")]
    jobs = [(i, args.pilot, lists[i % len(lists)], i, args.keep) for i in range(args.games)]
    with mp.get_context("spawn").Pool(args.workers, maxtasksperchild=4000) as pool:
        rows = pool.map(collect, jobs, chunksize=50)
    cut = int(0.8 * len(rows))

    def stack(part):
        return (np.array([f for xs, _ in part for f in xs]), np.array([v for _, ys in part for v in ys]))

    x_train, y_train = stack(rows[:cut])
    x_test, y_test = stack(rows[cut:])
    w = fit(x_train, y_train)
    hand = np.array([HAND_WEIGHTS[n] for n in FEATURES])
    report = {"games": args.games, "train_positions": len(y_train), "test_positions": len(y_test),
              "base_rate": round(float(y_test.mean()), 4), "learned": scores(x_test, y_test, w),
              "hand_set": scores(x_test, y_test, hand), "decks": args.decks, "pilot": args.pilot}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(dict(zip(FEATURES, map(float, w), strict=True)), indent=1) + "\n")
    log = engine.ROOT / "results/tuning" / f"{args.out.stem}.json"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps(report, indent=1))


if __name__ == "__main__":
    main()
