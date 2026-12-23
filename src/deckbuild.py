"""Make legal decks from card statistics, and small random changes to them.

Only numbers from the simulator's card table are used (HP, damage, energy cost, card type),
never hand-picked card names.
"""

from __future__ import annotations

import random
from collections import Counter

from . import engine

engine.setup()

from bots.cards import BASIC_ENERGY, CARDS, ITEM, POKEMON, SPECIAL_ENERGY, STADIUM, SUPPORTER, TOOL
from bots.view import attacks_of

TRAINERS = [i for i, c in CARDS.items() if c.cardType in (ITEM, TOOL, SUPPORTER, STADIUM)]
ENERGY_OF = {}
for _i, _c in sorted(CARDS.items()):
    if _c.cardType == BASIC_ENERGY:
        ENERGY_OF.setdefault(int(_c.energyType), _i)


def strength(card_id: int) -> float:
    """How good an attacker looks on paper: damage per energy, scaled by HP."""
    best = max((a.damage / (1 + len(a.energies)) for a in attacks_of(card_id)), default=0.0)
    return best * (CARDS[card_id].hp / 100) ** 0.5


def attackers(etype: int) -> list[int]:
    """Pokemon whose attacks can be paid with one basic energy type."""
    out = []
    for i, c in CARDS.items():
        if c.cardType == POKEMON and c.energyType == etype and any(
                a.damage > 0 and all(e in (0, etype) for e in a.energies) for a in attacks_of(i)):
            out.append(i)
    return sorted(out, key=lambda i: -strength(i))


def is_legal(deck: list[int]) -> bool:
    if len(deck) != 60:
        return False
    names = Counter(CARDS[c].name for c in deck if CARDS[c].cardType != BASIC_ENERGY)
    if any(n > 4 for n in names.values()):
        return False
    if sum(CARDS[c].aceSpec for c in deck) > 1:
        return False
    return any(CARDS[c].cardType == POKEMON and CARDS[c].basic for c in deck)


def energy_type(deck: list[int]) -> int:
    counts = Counter(CARDS[c].energyType for c in deck if CARDS[c].cardType == BASIC_ENERGY)
    return int(counts.most_common(1)[0][0]) if counts else 0


def random_deck(etype: int, rng: random.Random) -> list[int]:
    """Three or four basic attackers, a spread of trainers, the rest basic energy."""
    basics = [i for i in attackers(etype) if CARDS[i].basic][:14]
    while True:
        deck: list[int] = []
        for card in rng.sample(basics, min(len(basics), rng.randint(3, 4))):
            deck += [card] * rng.randint(3, 4)
        for card in rng.sample(TRAINERS, 9):
            deck += [card] * rng.randint(2, 4)
        deck = deck[:44]
        deck += [ENERGY_OF[etype]] * (60 - len(deck))
        if is_legal(deck):
            return deck


def _candidates(deck: list[int], etype: int, rng: random.Random) -> int:
    """A card to add: a trainer, a Pokemon (possibly an evolution) or energy."""
    kind = rng.random()
    if kind < 0.45:
        return rng.choice(TRAINERS)
    if kind < 0.60:
        return ENERGY_OF[etype]
    if kind < 0.68:
        special = [i for i, c in CARDS.items() if c.cardType == SPECIAL_ENERGY]
        return rng.choice(special) if special else ENERGY_OF[etype]
    pool = attackers(etype)
    names = {CARDS[c].name for c in deck}
    evolutions = [i for i in pool if not CARDS[i].basic and CARDS[i].evolvesFrom in names]
    if evolutions and rng.random() < 0.3:
        return rng.choice(evolutions)
    basics = [i for i in pool if CARDS[i].basic]
    return rng.choice(basics[:25] if rng.random() < 0.8 else basics)


def mutate(deck: list[int], rng: random.Random, max_swaps: int = 3) -> list[int]:
    """Swap one to ``max_swaps`` groups of cards, keeping the deck legal."""
    etype = energy_type(deck)
    while True:
        new = list(deck)
        for _ in range(rng.randint(1, max_swaps)):
            out = rng.choice(new)
            add = rng.choice(new) if rng.random() < 0.25 else _candidates(new, etype, rng)
            k = rng.choice((1, 1, 2, 2, 3, 4))
            for _ in range(min(k, new.count(out))):
                new.remove(out)
                new.append(add)
        if sorted(new) != sorted(deck) and is_legal(new):
            return new
