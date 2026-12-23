"""v0: a random legal move."""

from __future__ import annotations

from .base import Bot


class RandomBot(Bot):
    name = "v0-random"

    def choose(self, obs: dict) -> list[int]:
        sel = obs["select"]
        hi = min(sel["maxCount"], len(sel["option"]))
        k = self.rng.randint(min(sel["minCount"], hi), hi)
        return self.rng.sample(range(len(sel["option"])), k)
