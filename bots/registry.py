"""Build a bot from a short spec such as ``search:n_det=8,horizon=game``."""

from __future__ import annotations

import json
from pathlib import Path

from .heuristic_bot import HeuristicBot
from .random_bot import RandomBot
from .rules_bot import RulesBot
from .search_bot import SearchBot

BOTS = {"random": RandomBot, "rules": RulesBot, "heuristic": HeuristicBot, "search": SearchBot}


def parse(spec: str) -> tuple[type, dict]:
    name, _, tail = spec.partition(":")
    kwargs: dict = {}
    for item in filter(None, tail.split(",")):
        key, _, raw = item.partition("=")
        if key == "prior":  # a deck file used to guess the opponent's cards
            kwargs[key] = [int(x) for x in Path(raw).read_text().split()]
        elif key in ("weights", "value_weights"):
            kwargs[key] = json.loads(Path(raw).read_text())
        else:
            try:
                kwargs[key] = json.loads(raw)
            except json.JSONDecodeError:
                kwargs[key] = raw
    return BOTS[name], kwargs


def make(spec: str | tuple[str, dict], deck: list[int], seed: int = 0):
    """``spec`` is a string (see ``parse``) or a ``(name, keyword arguments)`` pair."""
    cls, kwargs = parse(spec) if isinstance(spec, str) else (BOTS[spec[0]], spec[1])
    return cls(deck, seed=seed, **kwargs)
