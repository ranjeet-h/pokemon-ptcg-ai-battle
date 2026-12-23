"""These need the simulator; they are skipped when it has not been downloaded."""

import importlib

import pytest


def test_missing_energy(sdk):
    view = importlib.import_module("bots.view")
    assert view.missing_energy([2, 2], [2, 0]) == 0
    assert view.missing_energy([3, 3], [2, 0]) == 1
    assert view.missing_energy([10], [2]) == 0  # a rainbow energy pays any type
    assert view.missing_energy([], [0, 0]) == 2


@pytest.mark.parametrize("spec", ["random", "rules", "heuristic", "search:n_det=2,n_cand=3"])
def test_games_finish_without_errors(sdk, spec):
    arena = importlib.import_module("src.arena")
    res = arena.match(spec, "random", games=8, workers=1)
    assert res["games"] == 8
    assert res["errors_a"] == res["errors_b"] == 0


def test_hidden_cards_match_the_counts(sdk):
    from src import decks
    from src.play import play

    hidden = importlib.import_module("bots.hidden")
    rules = importlib.import_module("bots.rules_bot")
    deck = decks.load("ref")
    checked = []

    class Probe(rules.RulesBot):
        def choose(self, obs):
            cur = obs["current"]
            me = cur["yourIndex"]
            if obs["select"].get("deck") is None:
                guess = hidden.sample(obs, self.deck, self.deck, self.rng)
                assert len(guess["your_deck"]) == cur["players"][me]["deckCount"]
                assert len(guess["your_prize"]) == len(cur["players"][me]["prize"])
                assert len(guess["opponent_hand"]) == cur["players"][1 - me]["handCount"]
                assert len(guess["opponent_deck"]) == cur["players"][1 - me]["deckCount"]
                checked.append(1)
            return super().choose(obs)

    play([Probe(deck, 1), Probe(deck, 2)], [deck, deck])
    assert checked
