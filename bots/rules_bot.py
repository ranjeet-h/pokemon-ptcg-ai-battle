"""v1: fixed priorities. Set up first, then use the hardest-hitting attack.

It looks only at the kind of each option and at printed attack damage.
"""

from __future__ import annotations

from cg.api import OptionType

from .base import Bot
from .cards import ATTACKS
from .view import ACTIVE

T = {t.name: int(t) for t in OptionType}
ORDER = [T["EVOLVE"], T["ABILITY"], T["PLAY"], T["ATTACH"]]
MAX_ACTIONS_PER_TURN = 30  # stops an ability that can be repeated for ever


class RulesBot(Bot):
    name = "v1-rules"

    def choose(self, obs: dict) -> list[int]:
        sel = obs["select"]
        options = sel["option"]
        if any(o["type"] == T["END"] for o in options):
            return [self._main(obs, options)]
        return list(range(min(sel["maxCount"], len(options))))

    def _main(self, obs: dict, options: list[dict]) -> int:
        if obs["current"]["turnActionCount"] < MAX_ACTIONS_PER_TURN:
            for kind in ORDER:
                found = [i for i, o in enumerate(options) if o["type"] == kind]
                if kind == T["ATTACH"]:
                    found = [i for i in found if options[i].get("inPlayArea") == ACTIVE] or found
                if found:
                    return found[0]
        attacks = [i for i, o in enumerate(options) if o["type"] == T["ATTACK"]]
        if attacks:
            return max(attacks, key=lambda i: ATTACKS[options[i]["attackId"]].damage)
        return next(i for i, o in enumerate(options) if o["type"] == T["END"])
