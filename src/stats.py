"""Win-rate statistics. A game scores 1 for a win, 0.5 for a draw and 0 for a loss."""

from __future__ import annotations

import math

Z95 = 1.959963984540054


def wilson(score: float, games: int, z: float = Z95) -> tuple[float, float]:
    """Wilson interval for a win rate (draws count half, which makes it slightly wide)."""
    if games == 0:
        return (0.0, 1.0)
    p = score / games
    denom = 1 + z * z / games
    centre = (p + z * z / (2 * games)) / denom
    half = z * math.sqrt(p * (1 - p) / games + z * z / (4 * games * games)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def p_value_vs_half(score: float, games: int) -> float:
    """Two-sided normal-approximation p-value for H0: win rate = 0.5."""
    if games == 0:
        return 1.0
    z = abs(score / games - 0.5) / math.sqrt(0.25 / games)
    return math.erfc(z / math.sqrt(2))


def holm(p_values: list[float], alpha: float = 0.05) -> list[bool]:
    """Holm step-down: which hypotheses are rejected with family-wise error ``alpha``."""
    order = sorted(range(len(p_values)), key=p_values.__getitem__)
    rejected = [False] * len(p_values)
    for rank, i in enumerate(order):
        if p_values[i] > alpha / (len(p_values) - rank):
            break
        rejected[i] = True
    return rejected


def games_needed(p1: float, p0: float = 0.5, alpha_z: float = Z95, power_z: float = 0.8416) -> int:
    """Games to tell ``p1`` from ``p0`` (two-sided 5%, 80% power by default)."""
    num = alpha_z * math.sqrt(p0 * (1 - p0)) + power_z * math.sqrt(p1 * (1 - p1))
    return math.ceil((num / (p1 - p0)) ** 2)
