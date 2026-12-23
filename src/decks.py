"""Deck lists. They live outside the repository (``decks/`` is git-ignored)."""

from __future__ import annotations

from pathlib import Path

from .engine import ROOT, sdk_dir


def path_of(name: str) -> Path:
    if name == "ref":  # the sample submission's deck
        return sdk_dir() / "deck.csv"
    p = Path(name)
    return p if p.suffix == ".csv" else ROOT / "decks" / f"{name}.csv"


def load(name: str) -> list[int]:
    cards = [int(x) for x in path_of(name).read_text().split()]
    if len(cards) != 60:
        raise ValueError(f"deck {name} has {len(cards)} cards, not 60")
    return cards


def save(name: str, cards: list[int]) -> Path:
    path = path_of(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(map(str, cards)) + "\n")
    return path
