"""Thin layer over the simulator's search (lookahead) functions.

The SDK converts every state to dataclasses. We keep plain dictionaries instead, so the
same heuristic code works on real observations and on searched ones.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

from cg import api


def _plain(raw: bytes, cls: type) -> SimpleNamespace:
    return SimpleNamespace(**json.loads(raw.decode()))


def _raw(fn, *args):
    """Call an SDK search function with plain-dictionary decoding, then restore the SDK."""
    original = api.json_to_dataclass
    api.json_to_dataclass = _plain
    try:
        return fn(*args)
    finally:
        api.json_to_dataclass = original


def begin(obs: dict, hidden: dict) -> dict:
    """Start a search from a real observation and a guess of every hidden card."""
    cur = obs["current"]
    root = SimpleNamespace(
        search_begin_input=obs["search_begin_input"],
        select=SimpleNamespace(deck=obs["select"].get("deck")),
        current=SimpleNamespace(
            yourIndex=cur["yourIndex"],
            players=[SimpleNamespace(deckCount=p["deckCount"], prize=p["prize"],
                                     handCount=p["handCount"], active=p["active"])
                     for p in cur["players"]],
        ),
    )
    return _raw(api.search_begin, root, hidden["your_deck"], hidden["your_prize"], hidden["opponent_deck"],
                hidden["opponent_prize"], hidden["opponent_hand"], hidden["opponent_active"], False)


def step(state: dict, select: list[int]) -> dict:
    return _raw(api.search_step, state["searchId"], select)


def end() -> None:
    api.search_end()
