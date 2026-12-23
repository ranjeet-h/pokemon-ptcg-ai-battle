"""How good is a position for one player? A linear model over board features.

The default weights are set by hand. ``src/train_value.py`` can learn them from
self-play with logistic regression; learned weights stay in ``models/`` (private).
"""

from __future__ import annotations

import math

from .view import active_of, energy_gap, in_play, ready_damage

FEATURES = (
    "bias", "prizes", "active_hp", "board_hp", "pokemon", "energy", "ready", "gap",
    "threat_to_them", "threat_to_me", "hand", "no_bench", "opp_no_bench", "deck_low", "opp_deck_low",
    "status", "prizes_late",
)

HAND_WEIGHTS = {
    "bias": 0.0, "prizes": 0.9, "active_hp": 0.3, "board_hp": 0.25, "pokemon": 0.15, "energy": 0.12,
    "ready": 0.35, "gap": -0.12, "threat_to_them": 0.5, "threat_to_me": -0.6, "hand": 0.05,
    "no_bench": -0.9, "opp_no_bench": 0.6, "deck_low": -0.8, "opp_deck_low": 0.5, "status": -0.25,
    "prizes_late": 0.4,
}


def _side(side: dict) -> tuple[float, float, int, int, int, float]:
    mons = in_play(side)
    active = active_of(side)
    energy = sum(min(len(p["energies"]), 4) for p in mons)
    ready = sum(1 for p in mons if ready_damage(p) > 0)
    gap = energy_gap(active) if active else 3
    return ((active["hp"] / 100 if active else 0.0), sum(p["hp"] for p in mons) / 100,
            len(mons), energy, ready, gap)


def features(current: dict, me: int) -> list[float]:
    """Features from player ``me``'s point of view. Uses only counts and board state."""
    mine, theirs = current["players"][me], current["players"][1 - me]
    a, b = _side(mine), _side(theirs)
    my_active, their_active = active_of(mine), active_of(theirs)
    my_turn = current["yourIndex"] == me
    to_them = to_me = 0.0
    if my_active and their_active:
        # The player about to move can still attach one energy.
        if ready_damage(my_active, their_active, extra=int(my_turn)) >= their_active["hp"]:
            to_them = 1.0 if my_turn else 0.5
        if ready_damage(their_active, my_active, extra=int(not my_turn)) >= my_active["hp"]:
            to_me = 1.0 if not my_turn else 0.5
    my_prizes, their_prizes = len(mine["prize"]), len(theirs["prize"])
    status = sum(mine[k] for k in ("poisoned", "burned", "asleep", "paralyzed", "confused"))
    status -= sum(theirs[k] for k in ("poisoned", "burned", "asleep", "paralyzed", "confused"))
    return [
        1.0,
        float(their_prizes - my_prizes),
        a[0] - b[0],
        a[1] - b[1],
        float(a[2] - b[2]),
        float(a[3] - b[3]),
        float(a[4] - b[4]),
        float(a[5] - b[5]),
        to_them,
        to_me,
        float(min(mine["handCount"], 10) - min(theirs["handCount"], 10)),
        float(not mine["bench"]),
        float(not theirs["bench"]),
        float(mine["deckCount"] <= 3),
        float(theirs["deckCount"] <= 3),
        float(status),
        float((my_prizes <= 2) - (their_prizes <= 2)),
    ]


def value(current: dict, me: int, weights: dict[str, float] | None = None) -> float:
    """Estimated chance that ``me`` wins, in [0, 1]."""
    result = current["result"]
    if result >= 0:
        return 1.0 if result == me else 0.0 if result == 1 - me else 0.5
    w = weights or HAND_WEIGHTS
    z = sum(w.get(name, 0.0) * x for name, x in zip(FEATURES, features(current, me), strict=True))
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, z))))
