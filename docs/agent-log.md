# Agent log

An AI coding assistant (Claude Code) did the work under the owner's direction. This log records
what was done, decided and approved, including mistakes.

## 2026-12-22

**Asked for by the owner:** a bot ladder with measured win rates as a public showcase; follow
the competition rules; no heavy runs on the laptop (use a personal server or Kaggle CPU); Kaggle
GPU at most 5 hours a day; ask before push, repository creation or submission.

**Planning**
- Read all competition pages with the Kaggle CLI; inspected the public simulator.
- Wrote a short plan (`docs/plan.md`). The owner asked for a second-model review; a
  `gpt-6.3-astra` review at medium effort said "approve with changes" (`docs/astra-review.md`).
- **Mistake caught by the review:** the first plan said the 600 s budget covered a whole
  best-of-3. The simulator code restores it for every game. Fixed.
- The review also asked for a fixed opponent panel, a larger confirmation sample and earlier
  packaging. All adopted.

**Approvals from the owner**
- Competition rules accepted on Kaggle by the owner.
- "Create repo make it public", keep working until the project is done, use the server or
  Kaggle CPU. Kaggle GPU allowed, at most 5 hours a day.
- Not yet approved: competition submission.

**Build**
- Harness first: parallel matches, seats and first-player choice rotated, Wilson intervals,
  crash, illegal-move and time-out accounting. The engine cannot be seeded, so comparisons are
  statistical.
- Bots v0 (random), v1 (rules), v2 (weighted heuristic), v3 (Monte Carlo search over guessed
  hidden cards).
- The search functions cost about 0.08 ms per step, far cheaper than feared. The server plays
  4,000 heuristic games in about 3 seconds.
- **First results, disappointing:** the hand-weighted heuristic scored only 51.3% against the
  simple rules (4,000 games). Most losses on the sample deck came from running out of Pokémon,
  so deck choice limits what skill can show. Next: evolve decks by self-play and tune the
  weights.

**Deck and weights**
- Deck evolution by self-play (keep the best, swap a few cards, repeat) beat the sample deck
  76% to 82% of the time with the hand-weighted bot piloting both sides.
- The owner noted that the server showed 100% CPU. Those were these jobs, run at low priority so
  that the server's other services come first. Same 4,000-game job: laptop 1,905 games/s, server
  1,429 games/s, Kaggle CPU 221 games/s.
- Cross-entropy tuning of the heuristic weights (40 generations). The tuned bot beats the
  hand-weighted one 52% to 82% of the time, depending on the deck. These are the decks it was
  tuned on, so it is not yet proof that it generalises.
- Created the public repository with documents only. The code waits until the matching public
  Kaggle notebook is ready, because the rules ask for public code to be shared on both.

**Search: a negative result, then the fix**
- Search with the tuned weights and the hand-set position value did **not** beat the tuned
  heuristic (44% to 50%). More samples did not help, which points to a biased score at the end
  of each look-ahead rather than to noise.
- A second `gpt-6.3-astra` review, of the code (`docs/astra-review-2.md`), found real bugs: one
  term of the hand-set value had its sign reversed, search state was not released on errors,
  the search deadline was not checked inside a round, truncated games were not flagged, and the
  Kaggle notebook did not carry all the code. All fixed.
- A position value learned by logistic regression from 60,000 games (test log loss 0.483
  against 0.553 for the hand-set one) turned search into a gain.
- Screen against the tuned heuristic, 400 games each, two decks:

  | search setting | win rate | s/game |
  |---|---|---|
  | hand value, 6 samples | 47.4% [42.5, 52.3] | 2.0 |
  | learned value, 6 samples | 57.8% [52.9, 62.5] | 2.0 |
  | learned value, 16 samples | 62.3% [57.4, 66.9] | 5.7 |
  | learned value, 16 samples, margin 0.1 | 59.4% [54.5, 64.1] | 5.2 |
  | learned value, 16 samples, margin 0 | 56.9% [52.0, 61.6] | 5.8 |
  | play each sample to the end, 16 samples | 74.5% [70.0, 78.5] | 26.8 |

- Playing each sample to the end of the game uses about 27 s of the 600 s budget on the
  server, so there is room for more samples. Second screen queued.
- Caveat found while checking this: the screen uses mirror games, and the bot's default guess
  for the opponent's deck is its own deck, which is then exactly right. The final evaluation
  must also measure a wrong guess.
- Set up unseen decks (energy types that no weight or value model ever saw) for the final
  evaluation, as the first review asked.
- Deck round-robin with the tuned bot (12 decks, 2,000 games per pair, no errors): the best two
  average 73% and 72% against the other eleven; the round-1 decks are now far behind.
- The owner asked for the learning notebook to follow the pattern of earlier projects. Rewrote
  `docs/LEARN.md` as a full study guide, built `docs/LEARN.ipynb` from it with 16 demos on a
  made-up game, and added a test that keeps the two in step. Three first-draft demos did not
  show what the text claimed (the "biased" judge was good, the leak demo went the wrong way,
  the ablation had no lesson); they were redesigned and re-run.
- The owner said the notebook is for a person to learn from and should be properly written, not
  assembled by a script. Rewrote it by hand as its own walkthrough (46 cells, every commentary
  checked against the printed output) and removed the builder.
- Built the three unseen decks (energy types 4, 5 and 7). Skipped the second search screen, which
  would have taken hours to choose a sample count: the final bot uses 16 samples, and the compute
  chart measures more and fewer.

**Packaging**
- **Bug caught by the clean-environment test:** the built package failed its first game. The
  simulator runs `main.py` without `__file__`, and the fallback assumed the hosted folder, so it
  could only work there. It now uses the path the code was compiled from.
- The check now also fails if the bot raised inside a game, because `main.py` answers legally on
  any error and would otherwise hide a broken search. Re-run: validation game and all games
  against the random agent pass, with 241 searched decisions and no failures over three games.

**Kaggle notebook**
- First private run completed (39 minutes). Its deck search reported 6 "errors". Replayed on the
  server: they are games that never end (about 1,650 turns, stopped at the decision limit), not
  crashes. They are now counted separately from errors.
- Its shortened deck search and tuning were too short to mean anything, so the second version
  starts the deck search from the sample deck and runs both for longer.

## 2026-12-23

**Final runs** (server, about 7 hours, 12 workers at low priority; no crashes, illegal moves or
time-outs in any match)
- The owner asked whether continuous load could damage the server. CPU rated to 105 °C; added a
  guard that moves the job to half the cores above 85 °C. Peak 89 °C; it stepped in several
  times for about a minute each.
- The connection to the server over its VPN address dropped during the night. The job was
  detached and unaffected; finished results were fetched over the home network.
- On unseen decks v7 wins 73% against v2 and 66% against v4. v5 to v6 to v7 are a few points
  each and not individually significant. Against the tuned heuristic, knowing the opponent's deck
  adds 7 points and hand-set weights cost 18, but that opponent is exactly the policy the search
  imagines, so the second number flatters the tuned weights.
- Submission choice: 32 samples (69% against 65% with 16, not a proven difference, well inside the
  time budget) and deck `e6_r2` (best average when the three strongest decks were replayed with
  the final bot).
- Final package (v7, 32 samples, `e6_r2`) checked in the clean environment: validation game
  completes, 30 of 30 against the random agent, at most 27 s of the 600 s budget used. Not
  submitted: that needs the owner's approval.
- Published the code on GitHub together with the public Kaggle notebook that carries the same
  code, as the competition rules require.
