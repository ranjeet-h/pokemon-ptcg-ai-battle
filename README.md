# Pokémon TCG AI Battle: a measured bot ladder

A personal project for the Kaggle simulation competition
[PTCG AI Battle Challenge (Playground)](https://www.kaggle.com/competitions/the-pokemon-company-ptcg-ai-battle-challenge-playground):
build a series of game-playing bots and **show, with win rates and confidence intervals**,
whether each one is really better than the last.

<!-- headline:start -->
**Result.** On three decks that nothing was ever tuned on, the final bot wins **73%** of games
against the hand-written heuristic and **66%** against the same heuristic with tuned weights
(600 games each, 95% intervals about ±4 points). The honest footnote: the last three steps of the
ladder add only a few points each, and are **not** individually proven.
<!-- headline:end -->

No Pokémon material (simulator, card data, card names, deck lists) is in this repository. New to
the ideas? Read [docs/LEARN.md](docs/LEARN.md) and run [docs/LEARN.ipynb](docs/LEARN.ipynb),
which use a made-up game.

## The game and the problem

Two players, 60-card decks. Each turn you set up creatures, give them energy and attack; knocking
out the opponent's creatures takes "prize" cards. The simulator hands a bot the visible board and a
list of legal options, and the bot returns the numbers of the options it picks.

What makes it hard:

- **Hidden information.** The opponent's hand, both deck orders and the prizes are unknown.
- **Luck.** Shuffles, draws and coin flips, none of which can be seeded. One game says little.
- **A time budget.** 600 seconds of thinking per game.
- **Deck choice.** 1,431 cards; which 60 you bring matters as much as how you play them.

## The ladder

| version | what it does | code |
|---|---|---|
| v0 random | any legal option | [bots/random_bot.py](bots/random_bot.py) |
| v1 rules | fixed priorities: set up, then hit as hard as possible | [bots/rules_bot.py](bots/rules_bot.py) |
| v2 heuristic | scores every option with about forty hand-set weights | [bots/heuristic_bot.py](bots/heuristic_bot.py) |
| v3 search | guesses the hidden cards, tries the best few options, lets v2 play on, scores the position by hand | [bots/search_bot.py](bots/search_bot.py) |
| v4 tuned | v2 with weights tuned by self-play (cross-entropy method) | [src/tune.py](src/tune.py) |
| v5 search+tuned | v3 using the v4 weights | |
| v6 learned value | v5 with a position value learned from 60,000 games | [src/train_value.py](src/train_value.py) |
| v7 play to end | v6 that plays every imagined game to the end, with more samples | |

## Results

Win rate of the version on the left against the version at the top, with 95% Wilson intervals.
`(n.s.)` marks a difference that is not significant after Holm's correction over all pairs.

<!-- ladder:start -->
| version | vs v0 | vs v1 | vs v2 | vs v3 | vs v4 | vs v5 | vs v6 |
|---|---|---|---|---|---|---|---|
| v1 rules | 85.5 [82.5, 88.1] |  |  |  |  |  |  |
| v2 heuristic | 97.6 [96.0, 98.5] | 82.9 [79.7, 85.7] |  |  |  |  |  |
| v3 search | 98.7 [97.4, 99.3] | 87.3 [84.4, 89.8] | 70.0 [66.2, 73.5] |  |  |  |  |
| v4 tuned | 98.0 [96.5, 98.9] | 83.8 [80.7, 86.6] | 66.8 [63.0, 70.5] | 47.5 [43.5, 51.5] (n.s.) |  |  |  |
| v5 search+tuned | 99.0 [97.8, 99.5] | 85.2 [82.1, 87.8] | 68.5 [64.7, 72.1] | 58.2 [54.3, 62.1] | 57.5 [53.5, 61.4] |  |  |
| v6 learned value | 98.7 [97.4, 99.3] | 86.3 [83.4, 88.8] | 71.7 [67.9, 75.1] | 62.1 [58.1, 65.9] | 64.0 [60.1, 67.7] | 53.7 [49.7, 57.6] (n.s.) |  |
| v7 play to end | 99.2 [98.1, 99.6] | 85.3 [82.3, 87.9] | 73.2 [69.5, 76.6] | 56.6 [52.6, 60.5] | 65.5 [61.6, 69.2] | 54.0 [50.0, 58.0] (n.s.) | 53.2 [49.2, 57.1] (n.s.) |
<!-- ladder:end -->

![Win rate of each version](docs/figures/ladder.png)

### How this was measured

- **Mirror matches:** both bots hold the same deck, so only the pilot differs.
- **Unseen decks:** the table above uses three decks of energy types that never took part in
  tuning weights or training the value model.
- **Balanced blocks:** games come in fours that swap seats and who chooses to go first.
- **An honest guess:** search has to assume something about the opponent's deck. In a mirror match
  "my own deck" would be exactly right, so the bots are given the sample deck instead, a wrong
  guess. The ablations show what knowing the deck would add.
- **Errors count:** a crash, illegal move or time-out loses the game and is reported.

On the four decks that *were* used for tuning (each version against the one before it):

<!-- tuning-decks:start -->
| step | win rate |
|---|---|
| v1 rules vs v0 random | 88.8 [86.4, 90.8] |
| v2 heuristic vs v1 rules | 82.7 [79.9, 85.2] |
| v3 search vs v2 heuristic | 66.0 [62.6, 69.2] |
| v4 tuned vs v3 search | 52.3 [48.9, 55.8] |
| v5 search+tuned vs v4 tuned | 50.4 [47.0, 53.9] |
| v6 learned value vs v5 search+tuned | 57.1 [53.6, 60.5] |
| v7 play to end vs v6 learned value | 52.9 [49.4, 56.3] |
<!-- tuning-decks:end -->

## Key findings

<!-- findings:start -->
1. **A deck can hide skill.** On the simulator's sample deck the scored heuristic is no better than
   fixed rules (50%). On other decks it wins 83% against them. Judging a bot on one deck
   would have thrown away a real improvement.
2. **Tuning alone got as far as naive search.** The tuned heuristic, which never looks ahead, is
   level with the first search bot (47.5% head to head, not significant).
3. **Search needs both a good rollout policy and an unbiased end.** With a hand-written position
   value and a short look-ahead, search did no better than the tuned heuristic. A learned value
   fixed that; playing each imagined game to the end then made the value almost irrelevant
   (hand-set value: 65% against 64% for the learned one).
4. **Knowing the opponent's deck is worth about 7 points** (64% to 71%; the intervals just
   overlap). Every ladder result uses a deliberately wrong guess.
5. **More thinking buys little.** Sixteen times the samples (2 to 32) moves the win rate from 62%
   to 69%, inside or near the noise. The bot uses a small part of its 600-second budget.
6. **Going first did not matter** for the final bot (66% first, 67% second).

The final submission is v7 with 32 samples and the `e6_r2` deck. Against the two other strongest
decks, piloted by the final bot, the match-ups go round in a circle (e6 beats e4, e1 beats e6, e4
beats e1), so there is no single best deck; `e6_r2` had the best average.
<!-- findings:end -->

## What one change does (ablations)

<!-- ablations:start -->
| setting | win rate vs tuned heuristic | games | s/game |
|---|---|---|---|
| final bot | 63.6 [58.8, 68.2] | 396 | 18.7 |
| exact opponent deck | 70.7 [66.0, 75.0] | 396 | 18.8 |
| hand-set weights | 45.5 [40.6, 50.4] | 396 | 23.0 |
| hand-set value | 65.4 [60.6, 69.9] | 396 | 18.9 |
| stop after opponent's turn | 59.9 [54.9, 64.6] | 396 | 4.4 |
| half the samples | 65.7 [60.9, 70.2] | 396 | 9.4 |
| 3 candidates | 62.9 [58.0, 67.5] | 396 | 12.8 |
| no margin | 64.1 [59.3, 68.7] | 396 | 18.3 |
<!-- ablations:end -->

![Win rate against thinking time](docs/figures/compute.png)

## Choosing the deck

Decks were evolved by self-play: keep a population, swap a few cards, play, keep the winners.
Then every deck played every other with the same pilot (v4), 2,000 games per pair. Deck names
give the energy type (`e1` to `e8`) and the evolution round; `ref` is the simulator's sample deck.
The card lists stay private.

![Deck evolution](docs/figures/decks.png)

*Each round used different opponent decks, so scores of round 1 (dashed) and round 2 are not comparable.*

<!-- deckmatch:start -->
| deck | mean win rate against the others | worst match-up |
|---|---|---|
| e4_r2 | 73.2 | 22.8 |
| e6_r2 | 72.4 | 30.9 |
| e1_r2 | 64.0 | 27.7 |
| ref | 60.4 | 38.2 |
| e7_r2 | 59.2 | 18.9 |
| e5_r2 | 52.5 | 15.2 |
| e3_r2 | 52.0 | 13.3 |
| e8_r2 | 50.6 | 12.5 |
| e6_r1 | 45.8 | 11.6 |
| e2_r2 | 34.2 | 6.2 |
| e2_r1 | 18.9 | 1.5 |
| e3_r1 | 16.7 | 1.5 |
<!-- deckmatch:end -->

The three strongest, played again with the final bot as pilot (200 games per pair):

<!-- deckmatch-final:start -->
| deck | mean win rate against the others | worst match-up |
|---|---|---|
| e6_r2 | 56.0 | 29.0 |
| e1_r2 | 48.8 | 26.5 |
| e4_r2 | 45.2 | 17.0 |
<!-- deckmatch-final:end -->

## Failure analysis

<!-- failures:start -->
| | wins | losses |
|---|---|---|
| games | 796 | 404 |
| ended: a side took all its prizes | 74% | 63% |
| ended: no creature left in play | 26% | 37% |
| ended: ran out of cards to draw | 0% | 0% |
| median length (turns) | 17 | 14 |
| over within 6 turns | 8% | 15% |
| prizes taken by the final bot | 5.3 | 1.5 |
| prizes taken by the opponent | 2.3 | 5.0 |

| unseen deck | win rate of the final bot |
|---|---|
| h4 | 74.5 [70.0, 78.5] |
| h5 | 70.8 [66.1, 75.0] |
| h7 | 53.8 [48.9, 58.6] |

Going first: 65.7%. Going second: 67.0%.

The search overruled the heuristic in 28% of 34,574 searched decisions. The most common changes:

| heuristic wanted to | search chose to | times |
|---|---|---|
| attach energy | attach energy (a different one) | 1,909 |
| play a card | play a card (a different one) | 1,621 |
| play a card | end the turn | 1,053 |
| pick a card | pick a card (a different one) | 924 |
| play a card | attack | 905 |
| attach energy | play a card | 703 |
<!-- failures:end -->

**Reading this.** Losses are one-sided: the final bot took 1.5 prizes on average against the
opponent's 5.0. More losses than wins end with no creature left (37% against 26%) and more are
over early, which points at bad draws rather than late-game mistakes. It never lost by running out
of cards. The search mostly changes *which* energy or card to use, and fairly often ends the turn
where the heuristic would have played another card.

## What did not work

<!-- negative:start -->
- **Search with a hand-written judge.** 47% against the tuned heuristic, and more samples did not
  help. The cause was bias, not noise.
- **Steps that are not proven on unseen decks.** v6 beats v5 by 54%, v7 beats v6 by 53%: both
  intervals allow for no difference after correction for multiple comparisons. Against older
  versions v6 is ahead of v5 almost everywhere, but v7 against v6 is mixed: better against v2 and
  v4, worse against v1 and v3.
- **Small search settings.** Halving the samples, trying 3 options instead of 5, and removing the
  "keep the heuristic's choice unless clearly better" margin changed nothing measurable.
- **One unseen deck where search did not help.** On `h7` the final bot wins 46% against the
  plain heuristic, which is within noise of even. Games there are short and often end because a
  side draws no creature.
- **The first ladder.** On the sample deck the heuristic beat the rules 51% of the time, which
  looked like wasted work until the decks changed.
<!-- negative:end -->

## Limitations

<!-- limitations:start -->
- **Only our own bots.** Nothing here says how the bot ranks against other competitors.
- **The ablations flatter the tuned bot.** They play against the tuned heuristic, which is also the
  policy the search uses to imagine the opponent, so its model of the opponent is perfect. This is
  why replacing the tuned weights costs so much there (64% to 46%). Against the hand-written
  heuristic the final bot (73%) is only a little ahead of the first, untuned search bot (70%).
- **Mirror matches** isolate the pilot but do not show how match-ups between decks change things.
- **400 to 800 games per comparison** give intervals of 3 to 5 points. Smaller effects are invisible.
- **Three unseen decks**, built by the same evolution method as the others.
- **Time limits on Kaggle's servers are not published**, and their processors are slower than the
  machine used here. The bot stops searching if its remaining time gets low.
- **Timings** come from a shared server that was briefly slowed several times to keep it cool.
<!-- limitations:end -->

## Next ideas

- Guess the opponent's deck from the cards they show, choosing among several known lists.
- Let imagined opponents play in more than one style, so the search cannot rely on a single model.
- Reuse the search tree between decisions (Monte Carlo tree search) and spend more of the budget.
- Evolve decks with the searching bot as pilot.
- Submit, and compare these internal gains with the public rating.

## Reproduce

You need to accept the competition rules on Kaggle and have the Kaggle CLI logged in.

```bash
make setup data test                 # environment (uv lockfile), simulator download, tests
make eval A=heuristic B=rules        # one match with a confidence interval
sh scripts/reproduce.sh              # decks, tuning, training, every table and chart (about half a day)
make package                         # dist/submission.tar.gz from configs/submission.json
python scripts/check_package.py dist/submission.tar.gz   # in an environment with kaggle-environments
```

Deck lists and trained weights are not published (competition rules), so your numbers will differ
a little: decks come from a random search and the simulator cannot be seeded. What was actually
run, and when, is in the [agent log](docs/agent-log.md).

## Repository

| path | contents |
|---|---|
| `bots/` | the ladder, the hidden-card guesser and the position value |
| `src/` | match runner, statistics, tournament, ablations, tuning, deck evolution, reports |
| `submission/`, `scripts/` | competition entry point, packaging and clean-environment check |
| `configs/` | exactly what each table compares |
| `results/` | match summaries behind the tables (numbers only) |
| `docs/` | [plan](docs/plan.md), [agent log](docs/agent-log.md), [rules notes](docs/rules-notes.md), two second-model reviews |

Built with an AI coding assistant under the owner's direction; the
[agent log](docs/agent-log.md) records who decided what, including the mistakes. Own code is MIT
licensed. Pokémon and its card game belong to their owners; this project is not affiliated.
