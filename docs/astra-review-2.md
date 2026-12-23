# Independent ML/RL engineering review

**Verdict:** The harness is a credible starting point, but the current results establish matchup-specific performance. Generalisation, search’s incremental value over tuned play, and submission reliability remain unproven. Given your 92% deck matchup, I would prioritise deck optimisation over deeper search.

## Critical

**1. Search globally modifies the simulator.** `bots/search_api.py:14`, `bots/registry.py:11`

Importing the registry replaces `cg.api.json_to_dataclass` process-wide, even for random-versus-heuristic matches. Workers reuse that modification across games. This could affect unrelated simulator calls and invalidate comparisons.

**Fix:** Isolate dictionary conversion inside the search adapter, restore any temporary patch in `finally`, and compare native versus adapted simulator behaviour.

**2. Public release would have a code-sharing compliance gap.** `src/build_kaggle_nb.py:28–30,79`, `notebooks/kaggle/kernel-metadata.json:7`

The notebook excludes packaging, submission, tests and its own builder. It is also configured private. A public GitHub release with only this private notebook would fail the sharing requirement in `docs/rules-notes.md`.

**Fix:** Mirror all publicly released competition code on Kaggle under MIT before publishing GitHub. Keep private development separate. Run notebook experiments in temporary directories with guaranteed cleanup. Lines 61–62 currently depend on reaching the final cell, risking retained decks and weights.

## High

**3. Selection bias and insufficient opponent diversity.** `src/tune.py:46–64`, `src/deckopt.py:35–48,56`, `results/decks/e6_r1.json:4`

All three saved deck runs optimise against `ref`. The final evaluation selects the maximum among surviving candidates using the same foes. That maximum remains upward-biased. Fresh games on four training decks measure repeatability, leaving unseen-deck performance unknown.

**Fix:** Reserve three independently generated, distinct unseen archetypes. Freeze weights, deck and search settings before evaluation. Run 800 fresh games per primary comparison, distributed in complete four-game blocks. Test bots in mirrors and decks against a frozen mixed panel using the same pilot. Report individual matchup scores and equal-weight means. Keep this panel untouched during selection.

**4. Silent draws and hidden opponent failures.** `src/play.py:21,52–87`, `src/pool.py:25–26`, `src/deckopt.py:45`

Exhausting 5,000 decisions silently scores a draw, even if the last action ended the game. Optimisers count only candidate errors, allowing opponent crashes to inflate fitness unnoticed. Final deck selection discards error counts entirely.

**Fix:** Check terminal state after the loop, flag truncations separately, record both sides’ failures and reject contaminated optimisation runs. Preserve genuine forfeits in ladder-equivalent scores.

**5. Submission fallback can itself be illegal.** `submission/main.py:7–34`, `scripts/check_package.py:24–43`

`range(maxCount)` can exceed available options. Import and construction failures escape the handler. The no-`__file__` fallback assumes a fixed installation path, while the checker extracts elsewhere. The global bot also retains RNG state across games if reused.

**Fix:** Clamp fallback counts to available options, initialise/reset on deck requests, and test both execution modes in isolated processes. Verify packaged configuration, SDK loading and repeated games. `scripts/package.py:30–46` also drops the configured seed and leaves file-based `prior` unresolved.

**6. Search cleanup and deadlines are unsafe.** `bots/search_bot.py:66–87,95–104`, `bots/search_api.py:38–43`

Deadlines are checked only after an entire candidate batch. Unexpected exceptions bypass cleanup. Search states are never individually released.

**Fix:** Guarantee `search_end()` after successful begin, check deadlines inside rollouts, discard incomplete comparison rounds and verify SDK state ownership before adding releases.

## Medium

**7. Evaluation balance and inference need tightening.** `src/arena.py:34–43,62–81`, `src/tournament.py:32–43`, `src/sweep.py:32–36`

Four-game rotation correctly balances seats and choice rights, assuming documented SDK semantics. Actual first-player frequency depends on policy. Integer division drops games and can leave incomplete blocks. Seeds repeat across decks. Holm covers tournament pairings only. Sweep opponent overrides are mislabelled.

**Fix:** Require complete blocks per stratum, record chooser and actual first-player counts, derive distinct evaluation seeds, retain game-level rows, and apply Holm across prespecified claims. Label half-draw rates as mean scores. Use stratified bootstrap intervals.

## Search improvements ranked by expected gain per hour

1. **Use tuned weights throughout search.** `bots/search_bot.py:29,50–51,103`. Compare tuned search directly against tuned heuristic. The saved 59.25% result costs 4.87 seconds/game against hand weights (`results/raw/s.json:12–15,32–34`).
2. **Improve candidate diversity and tactical sequencing.** `bots/heuristic_bot.py:113–120`, `bots/search_bot.py:38–48`. Positive setup always precedes attacks. Deduplicate equivalent actions, prioritise winning attacks and reserve slots for retreat, attachment and alternative attacks.
3. **Fix opponent sampling.** `bots/hidden.py:34–59,74–92`. Own-deck priors favour mirrors. Unrestricted filler and unadjusted trainers can create impossible worlds. Use a weighted archetype library conditioned on revealed cards. I found no direct opponent-deck leak.
4. **Correct leaf evaluation.** `bots/value.py:42–49,70` reverses the late-prize advantage and assumes a free wildcard attachment. Fix both. `src/train_value.py:41–44,82–93` correctly splits by game but retains forfeits, drops draws and tests familiar decks. Exclude failures, label draws 0.5 and validate on unseen decks.

**Unverified:** SDK masking, search-root independence, cleanup semantics, hosted limits, package execution and actual competition-page compliance. This was a static, offline review.

## Three things to do first

1. Fix simulator isolation, scoring and submission safety.
2. Freeze an unseen evaluation panel and benchmark tuned pilots across evolved decks.
3. Optimise deck robustness, then measure tuned search’s incremental gain at fixed compute.