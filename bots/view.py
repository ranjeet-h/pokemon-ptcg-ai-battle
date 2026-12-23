"""Read facts out of the raw observation dictionary."""

from __future__ import annotations

from .cards import ATTACKS, CARDS, COLORLESS, RAINBOW

# AreaType values used by options.
DECK, HAND, DISCARD_PILE, ACTIVE, BENCH, PRIZE, STADIUM_AREA, LOOKING = 1, 2, 3, 4, 5, 6, 7, 12


def card_at(obs: dict, area: int | None, index: int | None, player: int | None) -> dict | None:
    """The card or Pokemon that an option points at, or ``None`` if it cannot be seen."""
    if area is None or index is None:
        return None
    cur = obs["current"]
    side = cur["players"][cur["yourIndex"] if player is None else player]
    if area == DECK:
        zone = obs["select"].get("deck")
    elif area == STADIUM_AREA:
        zone = cur["stadium"]
    elif area == LOOKING:
        zone = cur.get("looking")
    else:
        name = {HAND: "hand", DISCARD_PILE: "discard", ACTIVE: "active", BENCH: "bench", PRIZE: "prize"}.get(area)
        zone = side.get(name) if name else None
    if not zone or not 0 <= index < len(zone):
        return None
    return zone[index]


def in_play(side: dict) -> list[dict]:
    return [p for p in side["active"] + side["bench"] if p]


def active_of(side: dict) -> dict | None:
    return side["active"][0] if side["active"] else None


def missing_energy(attached: list[int], cost: list[int]) -> int:
    """How many more energy an attack needs. Cost type 0 accepts anything."""
    have: dict[int, int] = {}
    for t in attached:
        have[t] = have.get(t, 0) + 1
    rainbow = have.pop(RAINBOW, 0)
    wild = missing = 0
    for t in cost:
        if t == COLORLESS:
            wild += 1
        elif have.get(t, 0):
            have[t] -= 1
        elif rainbow:
            rainbow -= 1
        else:
            missing += 1
    return missing + max(0, wild - sum(have.values()) - rainbow)


def damage_to(attacker_id: int, damage: int, defender_id: int) -> int:
    """Printed damage after weakness and resistance (card effects are not modelled)."""
    if damage <= 0:
        return 0
    etype = CARDS[attacker_id].energyType
    defender = CARDS[defender_id]
    if defender.weakness is not None and defender.weakness == etype:
        damage *= 2
    if defender.resistance is not None and defender.resistance == etype:
        damage -= 30
    return max(0, damage)


def attacks_of(card_id: int) -> list:
    return [ATTACKS[a] for a in CARDS[card_id].attacks if a in ATTACKS]


def best_damage(card_id: int) -> int:
    return max((a.damage for a in attacks_of(card_id)), default=0)


def ready_damage(mon: dict, defender: dict | None = None, extra: int = 0) -> int:
    """Best damage this Pokemon can deal with its energy (plus ``extra`` wildcard energy)."""
    energies = mon["energies"] + [RAINBOW] * extra
    best = 0
    for atk in attacks_of(mon["id"]):
        if missing_energy(energies, atk.energies) == 0:
            dmg = damage_to(mon["id"], atk.damage, defender["id"]) if defender else atk.damage
            best = max(best, dmg)
    return best


def energy_gap(mon: dict, energies: list[int] | None = None) -> int:
    """Energy still needed for the Pokemon's strongest attack (0 when it has no damaging attack)."""
    attacks = [a for a in attacks_of(mon["id"]) if a.damage > 0]
    if not attacks:
        return 0
    top = max(attacks, key=lambda a: a.damage)
    return missing_energy(mon["energies"] if energies is None else energies, top.energies)


def prize_value(card_id: int) -> int:
    card = CARDS[card_id]
    return 3 if card.megaEx else 2 if card.ex else 1
