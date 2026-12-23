"""Play one game between two agents and record what happened."""

from __future__ import annotations

import time
from dataclasses import asdict, dataclass, field

from . import engine

engine.setup()

from cg.game import battle_finish, battle_select, battle_start

TIME_BUDGET = 600.0  # seconds per agent per game, as in the public simulator
MAX_DECISIONS = 5000
RESULT_LOG = 23


@dataclass
class Game:
    winner: int = 2  # 0 or 1; 2 means a draw
    reason: int = 0  # engine's reason code for the end of the game
    turns: int = 0
    first: int = -1  # which player went first
    decisions: list[int] = field(default_factory=lambda: [0, 0])
    seconds: list[float] = field(default_factory=lambda: [0.0, 0.0])
    slowest: list[float] = field(default_factory=lambda: [0.0, 0.0])
    prizes_left: list[int] = field(default_factory=lambda: [6, 6])
    error_side: int = -1  # side that lost through a crash, illegal move or time-out
    error: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


def _legal(action, select: dict) -> bool:
    if not isinstance(action, list) or not all(isinstance(i, int) for i in action):
        return False
    if len(set(action)) != len(action):
        return False
    lo = min(select["minCount"], len(select["option"]))
    return lo <= len(action) <= select["maxCount"] and all(0 <= i < len(select["option"]) for i in action)


def play(agents, decks, reverse: bool = False, budget: float = TIME_BUDGET, on_decision=None) -> Game:
    """``agents[i]`` plays ``decks[i]``. ``reverse`` gives player 1 the choice of going first."""
    game = Game()
    obs, start = battle_start(decks[0], decks[1], reverse)
    if obs is None:
        raise ValueError(f"deck of player {start.errorPlayer} was rejected (error {start.errorType})")
    try:
        for _ in range(MAX_DECISIONS + 1):
            cur = obs["current"]
            if cur["result"] >= 0:
                game.winner = cur["result"]
                game.reason = next((x.get("reason", 0) for x in obs["logs"] if x["type"] == RESULT_LOG), 0)
                break
            if sum(game.decisions) >= MAX_DECISIONS:
                game.error = "truncated"
                break
            side = cur["yourIndex"]
            obs["remainingOverageTime"] = budget - game.seconds[side]
            if on_decision:
                on_decision(obs)
            t0 = time.perf_counter()
            try:
                action = agents[side](obs)
                error = "" if _legal(action, obs["select"]) else "illegal"
            except Exception as exc:  # noqa: BLE001 - any crash loses the game, as on the ladder
                action, error = None, f"crash: {type(exc).__name__}: {exc}"
            spent = time.perf_counter() - t0
            game.decisions[side] += 1
            game.seconds[side] += spent
            game.slowest[side] = max(game.slowest[side], spent)
            if not error and game.seconds[side] > budget:
                error = "timeout"
            if not error:
                try:
                    obs = battle_select(action)
                except (ValueError, IndexError) as exc:
                    error = f"illegal: {type(exc).__name__}"
            if error:
                game.winner, game.error_side, game.error = 1 - side, side, error
                break
        cur = obs["current"]
        game.turns = cur["turn"]
        game.first = cur["firstPlayer"]
        game.prizes_left = [len(p["prize"]) for p in cur["players"]]
    finally:
        battle_finish()
    return game
