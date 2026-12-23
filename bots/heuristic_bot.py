"""v2: a weighted score for every legal option.

Each option gets a score from the board state (energy still needed, knock-outs,
prizes at stake, hand size, deck size). The weights are a plain dictionary, so they
can be set by hand or tuned by self-play (``src/tune.py``).

On the main menu the bot does every useful set-up action first and attacks last,
because attacking ends the turn.
"""

from __future__ import annotations

from cg.api import OptionType, SelectContext

from .base import Bot
from .cards import ATTACKS, BASIC_ENERGY, CARDS, ITEM, POKEMON, SPECIAL_ENERGY, STADIUM, SUPPORTER, TOOL
from .view import (
    ACTIVE,
    active_of,
    best_damage,
    card_at,
    damage_to,
    energy_gap,
    in_play,
    prize_value,
    ready_damage,
)

T = {t.name: int(t) for t in OptionType}
C = {c.name: int(c) for c in SelectContext}

WEIGHTS: dict[str, float] = {
    "attack_base": 20.0,
    "attack_damage": 10.0,  # per 100 damage
    "attack_ko": 30.0,
    "attack_prize": 15.0,  # per prize taken by the knock-out
    "attack_self_deck": 0.0,
    "attach_base": 40.0,
    "attach_active": 8.0,
    "attach_progress": 20.0,
    "attach_power": 5.0,  # per 100 damage of the target's best attack
    "attach_surplus": -25.0,
    "attach_doomed": -12.0,
    "tool_base": 35.0,
    "evolve_base": 60.0,
    "evolve_energy": 4.0,
    "evolve_active": 4.0,
    "bench_base": 50.0,
    "bench_crowded": -10.0,  # per Pokemon already on the bench
    "item_base": 45.0,
    "supporter_base": 42.0,
    "supporter_small_hand": 4.0,  # per card below seven in hand
    "stadium_base": 30.0,
    "ability_base": 35.0,
    "deck_low": -60.0,  # drawing when the deck is nearly empty
    "retreat_base": -20.0,
    "retreat_gain": 35.0,
    "retreat_danger": 15.0,
    "discard_play": -5.0,
    "pick_hp": 10.0,  # per 100 HP
    "pick_damage": 10.0,  # per 100 damage
    "pick_ready": 25.0,
    "pick_energy": 6.0,
    "pick_prize_risk": -8.0,
    "hand_energy": 30.0,
    "hand_basic": 25.0,
    "hand_evolution": 45.0,
    "hand_supporter": 28.0,
    "hand_item": 18.0,
    "go_first": 1.0,
}

MAX_ACTIONS_PER_TURN = 30
# Choosing these contexts costs us the card, so take as few and as cheap as allowed.
LOSING = {C[n] for n in ("DISCARD", "TO_DECK", "TO_DECK_BOTTOM", "TO_PRIZE", "DISCARD_ENERGY_CARD",
                         "DISCARD_TOOL_CARD", "DISCARD_CARD_OR_ATTACHED_CARD", "DISCARD_ENERGY",
                         "TO_DECK_ENERGY")}
ACTIVATING = {C[n] for n in ("SETUP_ACTIVE_POKEMON", "SWITCH", "TO_ACTIVE")}
HARMING = {C[n] for n in ("DAMAGE", "DAMAGE_COUNTER", "DAMAGE_COUNTER_ANY")}
HEALING = {C[n] for n in ("HEAL", "REMOVE_DAMAGE_COUNTER")}
ATTACHING = {C[n] for n in ("ATTACH_TO",)}


class HeuristicBot(Bot):
    name = "v2-heuristic"

    def __init__(self, deck: list[int], seed: int = 0, weights: dict[str, float] | None = None):
        super().__init__(deck, seed)
        self.w = {**WEIGHTS, **(weights or {})}

    # ------------------------------------------------------------------ choose
    def choose(self, obs: dict) -> list[int]:
        sel = obs["select"]
        options = sel["option"]
        if sel["context"] == C["MAIN"]:
            return [self.main_choice(obs)]
        scores = self.scores(obs)
        order = sorted(range(len(options)), key=lambda i: (-scores[i], i))
        hi = min(sel["maxCount"], len(options))
        lo = min(sel["minCount"], hi)
        if sel["context"] in LOSING:
            return order[:lo]
        k = lo
        while k < hi and scores[order[k]] >= 0:
            k += 1
        return order[:k]

    def main_choice(self, obs: dict) -> int:
        options = obs["select"]["option"]
        scores = self.scores(obs)
        attacks = [i for i, o in enumerate(options) if o["type"] == T["ATTACK"]]
        ends = [i for i, o in enumerate(options) if o["type"] == T["END"]]
        if obs["current"]["turnActionCount"] < MAX_ACTIONS_PER_TURN:
            setup = [i for i, o in enumerate(options)
                     if o["type"] not in (T["ATTACK"], T["END"]) and scores[i] > 0]
            if setup:
                return max(setup, key=scores.__getitem__)
        if attacks:
            return max(attacks, key=scores.__getitem__)
        return ends[0] if ends else max(range(len(options)), key=scores.__getitem__)

    def scores(self, obs: dict) -> list[float]:
        main = obs["select"]["context"] == C["MAIN"]
        score = self._score_main if main else self._score_pick
        return [score(obs, o) for o in obs["select"]["option"]]

    # ------------------------------------------------------------- main menu
    def _score_main(self, obs: dict, o: dict) -> float:
        w, cur = self.w, obs["current"]
        me = cur["players"][cur["yourIndex"]]
        opp = cur["players"][1 - cur["yourIndex"]]
        kind = o["type"]
        mine, theirs = active_of(me), active_of(opp)

        if kind == T["END"]:
            return 0.0
        if kind == T["ATTACK"]:
            atk = ATTACKS[o["attackId"]]
            dmg = damage_to(mine["id"], atk.damage, theirs["id"]) if mine and theirs else atk.damage
            score = w["attack_base"] + w["attack_damage"] * dmg / 100
            if theirs and dmg >= theirs["hp"]:
                score += w["attack_ko"] + w["attack_prize"] * prize_value(theirs["id"])
            if me["deckCount"] <= 3:
                score += w["attack_self_deck"]
            return score
        if kind == T["ATTACH"]:
            card = card_at(obs, o.get("area"), o.get("index"), cur["yourIndex"])
            target = card_at(obs, o.get("inPlayArea"), o.get("inPlayIndex"), cur["yourIndex"])
            if not card or not target:
                return w["attach_base"]
            if CARDS[card["id"]].cardType == TOOL:
                return w["tool_base"] + (w["attach_active"] if o.get("inPlayArea") == ACTIVE else 0)
            return self._attach_score(target, CARDS[card["id"]].energyType,
                                      o.get("inPlayArea") == ACTIVE, theirs)
        if kind == T["EVOLVE"]:
            target = card_at(obs, o.get("inPlayArea"), o.get("inPlayIndex"), cur["yourIndex"])
            energy = len(target["energies"]) if target else 0
            active = w["evolve_active"] if o.get("inPlayArea") == ACTIVE else 0
            return w["evolve_base"] + w["evolve_energy"] * energy + active
        if kind == T["PLAY"]:
            card = card_at(obs, 2, o.get("index"), cur["yourIndex"])
            if not card:
                return w["item_base"]
            ctype = CARDS[card["id"]].cardType
            if ctype == POKEMON:
                return w["bench_base"] + w["bench_crowded"] * len(me["bench"])
            low = w["deck_low"] if me["deckCount"] <= 5 else 0.0
            if ctype == SUPPORTER:
                return w["supporter_base"] + w["supporter_small_hand"] * max(0, 7 - me["handCount"]) + low
            if ctype == STADIUM:
                return w["stadium_base"]
            return w["item_base"] + low
        if kind == T["ABILITY"]:
            return w["ability_base"] + (w["deck_low"] if me["deckCount"] <= 5 else 0.0)
        if kind == T["RETREAT"]:
            score = w["retreat_base"]
            if mine and theirs:
                here = ready_damage(mine, theirs)
                there = max((ready_damage(p, theirs) for p in me["bench"]), default=0)
                if there > here:
                    score += w["retreat_gain"]
                    if ready_damage(theirs, mine) >= mine["hp"]:
                        score += w["retreat_danger"]
            return score
        if kind == T["DISCARD"]:
            return w["discard_play"]
        return 1.0

    def _attach_score(self, target: dict, energy_type: int, active: bool, threat: dict | None) -> float:
        w = self.w
        gap = energy_gap(target)
        after = energy_gap(target, target["energies"] + [energy_type])
        score = w["attach_base"] + w["attach_power"] * best_damage(target["id"]) / 100
        if after < gap:
            score += w["attach_progress"]
        if gap == 0:
            score += w["attach_surplus"]
        if active:
            score += w["attach_active"]
            if threat and ready_damage(threat, target) >= target["hp"] and after > 0:
                score += w["attach_doomed"]
        return score

    # ------------------------------------------------------- other decisions
    def _score_pick(self, obs: dict, o: dict) -> float:
        w, cur, sel = self.w, obs["current"], obs["select"]
        context = sel["context"]
        kind = o["type"]
        if kind == T["YES"]:
            return self.w["go_first"] if context == C["IS_FIRST"] else 1.0
        if kind == T["NO"]:
            return 0.0
        if kind == T["NUMBER"]:
            return float(o.get("number") or 0)
        if kind == T["ATTACK"]:
            atk = ATTACKS.get(o.get("attackId"))
            return atk.damage if atk else 0.0
        player = o.get("playerIndex")
        card = card_at(obs, o.get("area"), o.get("index"), player)
        if card is None:
            return 1.0
        own = player is None or player == cur["yourIndex"]
        mon = card if "hp" in card else None
        if context in HARMING and mon:
            if own:
                return -mon["hp"] / 100
            return 100.0 * prize_value(mon["id"]) / max(mon["hp"], 10) * 10
        if context in HEALING and mon:
            return (mon["maxHp"] - mon["hp"]) * (1.0 if own else -1.0)
        if context in ATTACHING and mon:
            energy = sel.get("contextCard") or sel.get("effect")
            etype = CARDS[energy["id"]].energyType if energy else 0
            return self._attach_score(mon, etype, o.get("area") == ACTIVE, None)
        if mon and not own:  # choosing the opponent's Pokemon (for example, forcing a switch)
            me = cur["players"][cur["yourIndex"]]
            mine = active_of(me)
            hit = ready_damage(mine, mon) if mine else 0
            return (100.0 * prize_value(mon["id"]) if hit >= mon["hp"] else 0.0) - mon["hp"] / 10
        if mon and context in ACTIVATING:
            opp = cur["players"][1 - cur["yourIndex"]]
            foe = active_of(opp)
            score = w["pick_hp"] * mon["hp"] / 100 + w["pick_energy"] * len(mon["energies"])
            score += w["pick_damage"] * best_damage(mon["id"]) / 100
            if ready_damage(mon, foe) > 0:
                score += w["pick_ready"]
            return score + w["pick_prize_risk"] * (prize_value(mon["id"]) - 1)
        return self._card_value(obs, card["id"])

    def _card_value(self, obs: dict, card_id: int) -> float:
        w, cur = self.w, obs["current"]
        me = cur["players"][cur["yourIndex"]]
        card = CARDS[card_id]
        hand = me["hand"] or []
        held = sum(1 for c in hand if c["id"] == card_id)
        copies = 0.5 ** max(0, held - 1)  # a second copy in hand is worth less
        if card.cardType == POKEMON:
            score = w["pick_hp"] * card.hp / 100 + w["pick_damage"] * best_damage(card_id) / 100
            if card.basic:
                score += w["hand_basic"] * (1.0 if len(in_play(me)) < 3 else 0.3)
            elif any(CARDS[p["id"]].name == card.evolvesFrom for p in in_play(me)):
                score += w["hand_evolution"]
            return score * copies
        if card.cardType in (BASIC_ENERGY, SPECIAL_ENERGY):
            has = any(CARDS[c["id"]].cardType in (BASIC_ENERGY, SPECIAL_ENERGY) for c in hand)
            return w["hand_energy"] * (0.4 if has else 1.0)
        if card.cardType == SUPPORTER:
            return w["hand_supporter"] * copies
        if card.cardType == ITEM:
            return w["hand_item"] * copies
        return 10.0 * copies
