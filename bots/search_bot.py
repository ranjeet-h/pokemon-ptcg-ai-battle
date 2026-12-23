"""v3: Monte Carlo lookahead over guessed hidden cards.

For each of ``n_det`` guesses of the hidden cards, try each of the ``n_cand`` options the
heuristic likes best, then let the heuristic play both sides until the opponent has had
a turn (``horizon="turn"``) or the game ends (``horizon="game"``). Score the final position
and pick the option with the best average. All options share the same guesses, so they
are compared like with like.
"""

from __future__ import annotations

import time

from . import hidden, search_api
from .heuristic_bot import C, HeuristicBot, T
from .value import value

SEARCHED = {C["MAIN"], C["SWITCH"], C["TO_ACTIVE"]}
KIND = {i: name for name, i in T.items()}
MAX_ROLLOUT = {"turn": 120, "game": 600}


class SearchBot(HeuristicBot):
    name = "v3-search"

    def __init__(self, deck: list[int], seed: int = 0, weights: dict | None = None,
                 value_weights: dict | None = None, n_det: int = 6, n_cand: int = 5,
                 horizon: str = "turn", prior: list[int] | None = None,
                 reserve_seconds: float = 120.0, decision_seconds: float = 3.0, margin: float = 0.02):
        super().__init__(deck, seed, weights)
        self.value_weights = value_weights
        self.n_det, self.n_cand, self.horizon = n_det, n_cand, horizon
        self.prior = list(prior or deck)
        self.reserve_seconds = reserve_seconds
        self.decision_seconds = decision_seconds
        self.margin = margin  # keep the heuristic's choice unless search is clearly better
        self.stats = {"searched": 0, "failed": 0, "changed": 0}

    def candidates(self, obs: dict) -> list[int]:
        options = obs["select"]["option"]
        scores = self.scores(obs)
        first = self.choose_heuristic(obs)[0]
        ranked = [first] + [i for i in sorted(range(len(options)), key=lambda i: -scores[i]) if i != first]
        keep = ranked[: self.n_cand]
        if obs["select"]["context"] == C["MAIN"]:
            attacks = [i for i in ranked if options[i]["type"] == T["ATTACK"]]
            if attacks and attacks[0] not in keep:
                keep[-1] = attacks[0]
        return keep

    def choose_heuristic(self, obs: dict) -> list[int]:
        return super().choose(obs)

    def choose(self, obs: dict) -> list[int]:
        sel = obs["select"]
        searchable = (
            sel["context"] in SEARCHED
            and sel["maxCount"] == 1
            and sel["minCount"] == 1
            and len(sel["option"]) > 1
            and sel.get("deck") is None
            and obs.get("search_begin_input")
            and obs.get("remainingOverageTime", 600) > self.reserve_seconds
        )
        if not searchable:
            return self.choose_heuristic(obs)
        try:
            return [self.search(obs)]
        except (ValueError, RuntimeError, IndexError):
            self.stats["failed"] += 1
            return self.choose_heuristic(obs)

    def search(self, obs: dict) -> int:
        cands = self.candidates(obs)
        me = obs["current"]["yourIndex"]
        turn = obs["current"]["turn"]
        totals = [0.0] * len(cands)
        rounds = 0
        deadline = time.perf_counter() + self.decision_seconds
        for _ in range(self.n_det):
            guess = hidden.sample(obs, self.deck, self.prior, self.rng)
            results = []
            try:
                root = search_api.begin(obs, guess)
                for c in cands:
                    results.append(self.rollout(search_api.step(root, [c]), me, turn))
                    if time.perf_counter() > deadline:
                        break
            finally:
                search_api.end()
            if len(results) < len(cands):
                break  # an unfinished round would favour the options tried first
            totals = [t + r for t, r in zip(totals, results, strict=True)]
            rounds += 1
            if time.perf_counter() > deadline:
                break
        if rounds == 0:
            return cands[0]
        best = max(range(len(cands)), key=totals.__getitem__)
        if (totals[best] - totals[0]) / rounds <= self.margin:
            best = 0
        self.stats["searched"] += 1
        if best != 0:
            self.stats["changed"] += 1
            # what kind of move was overruled, and by what (for the failure analysis)
            was, now = (KIND[obs["select"]["option"][cands[i]]["type"]] for i in (0, best))
            key = f"{was}->{now}"
            self.stats[key] = self.stats.get(key, 0) + 1
        return cands[best]

    def rollout(self, state: dict, me: int, turn: int) -> float:
        for _ in range(MAX_ROLLOUT[self.horizon]):
            obs = state["observation"]
            cur = obs["current"]
            if cur["result"] >= 0:
                break
            if self.horizon == "turn" and cur["turn"] >= turn + 2 and cur["yourIndex"] == me:
                break
            state = search_api.step(state, self.choose_heuristic(obs))
        return value(state["observation"]["current"], me, self.value_weights)
