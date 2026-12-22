# Independent review of `docs/plan.md`

The project is well suited to a job-hunting portfolio. Its strongest potential contribution is a credible experimental comparison of decision-making strategies under imperfect information.

## Answers to the five questions

### 1. Is Monte Carlo/MCTS the right main bet?

**Monte Carlo rollouts are worth testing. Full MCTS should be optional.**

Start with a strong heuristic policy, then compare one-step evaluation and selective rollouts over the most promising actions. Sample hidden states consistent with observed information.

Naive determinization introduces strategy fusion, where the search effectively makes decisions using information unavailable to the real agent.

Before investing in MCTS, measure search throughput, branching factors, decisions per game and p99 latency. Require a measurable improvement over cheaper search at equal compute budgets.

### 2. How should a five-percentage-point gain be detected?

For a two-sided 5% significance level and 80% power, assuming independent outcomes and negligible draws:

| Comparison | Approximate sample size |
|---|---:|
| Direct head-to-head, 50% versus 55% | 783 matches |
| Two agents against the same opponent pool, 50% versus 55% | 1,565 matches per agent |

I recommend:

- Screen candidates with 100–200 matches each.
- Freeze the winning candidate before confirmation.
- Run approximately 800 fresh head-to-head matches, balanced across seats.
- Use a group-sequential test with predeclared interim looks and O’Brien–Fleming boundaries if early stopping matters. Recalculate maximum sample size accordingly.
- Apply Holm correction across multiple confirmatory comparisons. A single independent, prespecified final comparison avoids that cost.

Use match-level scores of 1, 0.5 and 0, report draws separately, and estimate confidence intervals with a stratified match-level bootstrap. Recalculate power using pilot variance.

Direct head-to-head establishes superiority over that opponent. General improvement requires a separate frozen opponent pool.

### 3. Should deck choice come first?

**Yes, establish one competent reference deck immediately.** Freeze it during initial policy comparisons. Subsequently test a small deck × policy matrix to separate deck strength, policy strength and interaction effects. Reserve unseen matchups for final evaluation.

### 4. What would strengthen the showcase?

Prioritize four deliverables:

- A reproducible experiment harness with versioned configurations and results.
- A win-rate versus compute-cost chart with uncertainty intervals.
- Controlled ablations showing which components actually help.
- A documented negative result explaining why a sophisticated method failed or proved too expensive.

A rigorous heuristic/search comparison is sufficient for a strong portfolio. A neural model is optional.

### 5. Does any step break competition rules?

No algorithmic step inherently violates the supplied rules. **The publication strategy needs tightening**, particularly around trained models, game-specific content and runnable notebooks.

## Ranked findings

| Severity | Category | Finding and concrete fix |
|---|---|---|
| **Critical** | Factual | The 600-second whole-match claim is incorrect for the public wrapper. `cabt.py:219–224` restores both players’ initial overage time between games. Budget per game locally and verify hosted behavior separately. |
| **Critical** | Rules | The rules’ definition of protected elements includes game logic, parameters, deck recipes and configuration. Models trained on those elements are restricted to competition use. Publish generic engineering code and sanitized aggregate results. Keep trained artifacts and competition-specific inputs private. Use synthetic examples for the public notebook. |
| **High** | Factual | The supplied wrapper exposes `search_begin_input`, but its Python bindings do not establish a usable branching/search API. Verify supported search operations, hidden-state substitution and availability inside submissions on day one. Maintain a search-free fallback. |
| **High** | Evaluation | Testing exclusively against earlier agents encourages overfitting and misses nontransitive matchups. Freeze a diverse opponent panel and reserve independent confirmation matches. |
| **High** | Evaluation | The probe measures individual random games through direct engine calls. It bypasses full episode orchestration and agent overhead. Benchmark realistic policies end-to-end. Count BO3 episodes as independent evaluation units. |
| **High** | Schedule | The saved timeline contains unresolved entry and submission deadline placeholders. January 8 is plausible but unconfirmed. Verify both dates immediately and move packaging and owner-approved validation to days 2–3. |
| **High** | Rules | The plan omits the explicit prohibition on episode ingress and egress. Ensure entirely offline inference, bundled dependencies where necessary and no external telemetry. Restrict shared-server data access to authorized participants. |
| **Medium** | Factual | Final ranking uses a Bradley–Terry tournament following approximately two weeks of continued games. Document this separately from the online Gaussian rating. |
| **Medium** | Schedule | MCTS, deck optimization, self-play tuning and value learning compete for limited time. Make day 9 the search decision point, freeze features by day 13 and preserve four days for confirmation and documentation. |

## Verification scope

I checked the saved competition description, evaluation, submission instructions, timeline, FAQ, rules, public simulator configuration, interpreter, Python bindings and probe source.

I could not independently verify hosted limits, runtime libraries, actual deadlines, search functionality, measured throughput or engine randomness. The probe design supports investigating randomness, but its execution results were unavailable. I did not execute code, access `data/`, modify files or publish anything.

**Verdict — Approve with changes.**