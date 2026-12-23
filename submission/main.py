"""Competition entry point. The last function defined here is the agent."""

import json
import os
import sys

# The simulator executes this file without ``__file__``, but the compiled code still knows its path.
HERE = os.path.dirname(os.path.abspath((lambda: None).__code__.co_filename))
if not os.path.exists(os.path.join(HERE, "config.json")):
    HERE = "/kaggle_simulations/agent"  # where the competition unpacks a submission
sys.path.insert(0, HERE)

from bots import registry


def _build():
    with open(os.path.join(HERE, "config.json")) as f:
        config = json.load(f)
    with open(os.path.join(HERE, "deck.csv")) as f:
        deck = [int(x) for x in f.read().split()]
    return registry.make((config["bot"], config.get("kwargs", {})), deck, seed=config.get("seed", 0))


_BOT = _build()


def agent(obs_dict):
    try:
        return _BOT(obs_dict)
    except Exception as exc:  # noqa: BLE001 - a crash would forfeit, so give any legal answer
        print("agent error:", type(exc).__name__, exc, file=sys.stderr)
        select = obs_dict.get("select")
        if select is None:
            return _BOT.deck
        return list(range(min(select["maxCount"], len(select["option"]))))
