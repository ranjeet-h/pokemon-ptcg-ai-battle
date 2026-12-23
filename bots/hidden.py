"""Guess the hidden cards (determinization).

Assumptions, stated so they can be challenged:

* Our own unseen cards are our deck list minus every card we can see; which of them are
  prizes is random.
* The opponent's deck list is unknown. We take the cards they have shown, and fill the rest
  from a *prior* list. By default the prior is our own deck. If the opponent's Pokemon are
  mostly not in the prior, we swap in more copies of what they showed plus matching energy.
"""

from __future__ import annotations

import random
from collections import Counter

from .cards import BASIC_ENERGY, CARDS, POKEMON


def visible_cards(current: dict, player: int) -> list[int]:
    side = current["players"][player]
    seen = [c["id"] for c in side["hand"] or []]
    seen += [c["id"] for c in side["discard"]]
    for mon in side["active"] + side["bench"]:
        if mon:
            seen.append(mon["id"])
            seen += [c["id"] for key in ("energyCards", "tools", "preEvolution") for c in mon[key]]
    seen += [c["id"] for c in current["stadium"] if c["playerIndex"] == player]
    seen += [c["id"] for c in side["prize"] if c]
    seen += [c["id"] for c in current.get("looking") or [] if c and c["playerIndex"] == player]
    return seen


def _draw(pool: list[int], n: int, filler: list[int], rng: random.Random) -> list[int]:
    if len(pool) < n:
        pool = pool + rng.choices(filler, k=n - len(pool))
    return rng.sample(pool, n)


def _energy_of_type(etype: int) -> int | None:
    return next((i for i, c in CARDS.items() if c.cardType == BASIC_ENERGY and c.energyType == etype), None)


def opponent_pool(seen: list[int], prior: list[int]) -> list[int]:
    shown = Counter(seen)
    mons = [c for c in shown if CARDS[c].cardType == POKEMON]
    known = sum(1 for c in mons if c in prior)
    if not mons or known * 2 >= len(mons):
        return list((Counter(prior) - shown).elements())
    pool: list[int] = []
    for c in mons:
        pool += [c] * max(0, 4 - shown[c])
    energies = [e for e in (_energy_of_type(CARDS[c].energyType) for c in mons) if e is not None]
    trainers = [c for c in prior if CARDS[c].cardType not in (POKEMON, BASIC_ENERGY)]
    pool += trainers
    for i in range(max(0, 60 - len(pool) - sum(shown.values()))):
        if energies:
            pool.append(energies[i % len(energies)])
    return pool


def sample(obs: dict, deck: list[int], prior: list[int], rng: random.Random) -> dict:
    cur = obs["current"]
    me = cur["yourIndex"]
    mine, theirs = cur["players"][me], cur["players"][1 - me]

    own = list((Counter(deck) - Counter(visible_cards(cur, me))).elements())
    hidden_prizes = sum(1 for c in mine["prize"] if c is None)
    in_select = obs["select"].get("deck") is not None
    n_deck = 0 if in_select else mine["deckCount"]
    own = _draw(own, n_deck + hidden_prizes, deck, rng)
    prizes = iter(own[n_deck:])

    pool = opponent_pool(visible_cards(cur, 1 - me), prior)
    face_down = bool(theirs["active"]) and theirs["active"][0] is None
    active: list[int] = []
    if face_down:
        basics = [c for c in pool if CARDS[c].cardType == POKEMON and CARDS[c].basic]
        basics = basics or [c for c in prior if CARDS[c].cardType == POKEMON and CARDS[c].basic]
        active = [rng.choice(basics)]
        if active[0] in pool:
            pool.remove(active[0])
    n_opp = theirs["deckCount"] + len(theirs["prize"]) + theirs["handCount"]
    cards = _draw(pool, n_opp, prior, rng)
    d, p = theirs["deckCount"], len(theirs["prize"])
    return {
        "your_deck": own[:n_deck],
        "your_prize": [c["id"] if c else next(prizes) for c in mine["prize"]],
        "opponent_deck": cards[:d],
        "opponent_prize": cards[d:d + p],
        "opponent_hand": cards[d + p:],
        "opponent_active": active,
    }
