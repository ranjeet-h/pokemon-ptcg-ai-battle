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
