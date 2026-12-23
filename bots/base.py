"""The agent protocol shared by every bot (the same call the competition makes)."""

from __future__ import annotations

import random


class Bot:
    name = "base"

    def __init__(self, deck: list[int], seed: int = 0):
        self.deck = list(deck)
        self.rng = random.Random(seed)

    def __call__(self, obs: dict) -> list[int]:
        if obs.get("select") is None:
            return self.deck
        return self.choose(obs)

    def choose(self, obs: dict) -> list[int]:
        raise NotImplementedError
