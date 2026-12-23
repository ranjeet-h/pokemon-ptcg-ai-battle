"""Write configs/ladder.json and configs/ablations.json from one description of the final bot.

    python scripts/build_configs.py --samples 32
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TUNED = "weights=models/weights.json"
LEARNED = "value_weights=models/value.json"
# The search has to guess the opponent's deck. In our mirror games its own deck would be exactly
# right, so every version is given the sample deck instead: a guess that is wrong on purpose.
PRIOR = "prior=decks/ref.csv"
HOLDOUT = ["h4", "h5", "h7"]  # never used to tune or train anything
TUNING = ["ref", "e2_r1", "e3_r1", "e6_r1"]


def search(*options: str) -> str:
    return "search:" + ",".join(options)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--samples", type=int, default=16, help="samples of the final play-to-end search")
    args = p.parse_args()
    n = args.samples

    learned = (TUNED, LEARNED, PRIOR, "n_det=16")
    final = (TUNED, LEARNED, PRIOR, "horizon=game", f"n_det={n}")
    versions = [
        ("v0 random", "random"),
        ("v1 rules", "rules"),
        ("v2 heuristic", "heuristic"),
        ("v3 search", search(PRIOR)),
        ("v4 tuned", "heuristic:" + TUNED),
        ("v5 search+tuned", search(TUNED, PRIOR)),
        ("v6 learned value", search(*learned)),
        ("v7 play to end", search(*final)),
    ]
    ladder = {"versions": [{"name": a, "spec": b} for a, b in versions],
              "decks": HOLDOUT, "games": 600, "seed": 101, "against": "all"}

    def row(label: str, *options: str) -> dict:
        return {"label": label, "spec": search(*options)}

    exact = tuple(o for o in final if o != PRIOR)  # own deck as the guess: exactly right in a mirror
    ablations = {
        "against": "heuristic:" + TUNED, "against_name": "tuned heuristic", "decks": HOLDOUT,
        "games": 400, "seed": 202,
        "rows": [
            row("final bot", *final),
            row("exact opponent deck", *exact),
            row("hand-set weights", LEARNED, PRIOR, "horizon=game", f"n_det={n}"),
            row("hand-set value", TUNED, PRIOR, "horizon=game", f"n_det={n}"),
            row("stop after opponent's turn", TUNED, LEARNED, PRIOR, f"n_det={n}"),
            row("half the samples", TUNED, LEARNED, PRIOR, "horizon=game", f"n_det={n // 2}"),
            row("3 candidates", *final, "n_cand=3"),
            row("no margin", *final, "margin=0"),
        ],
    }
    compute = {**ablations, "seed": 303, "rows": [
        *[row(f"{k} to end", TUNED, LEARNED, PRIOR, "horizon=game", f"n_det={k}") for k in (2, 4, 8, 16, n * 2)],
        *[row(f"{k} one turn", TUNED, LEARNED, PRIOR, f"n_det={k}") for k in (2, 16, 64)],
    ]}
    tuning = {**ladder, "decks": TUNING, "seed": 404, "games": 800, "against": "previous"}
    for name, cfg in [("ladder", ladder), ("ladder-tuning-decks", tuning), ("ablations", ablations),
                      ("compute", compute)]:
        (ROOT / "configs" / f"{name}.json").write_text(json.dumps(cfg, indent=1) + "\n")


if __name__ == "__main__":
    main()
