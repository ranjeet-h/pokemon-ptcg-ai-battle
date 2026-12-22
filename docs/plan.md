# PTCG AI Battle: plan for review

Status: revised after review (`docs/astra-review.md`), not yet approved. Written 2026-12-22. No bot code exists yet.

## Goal
A Pokémon TCG battle bot whose improvement is shown with measured win rates, published as a GitHub showcase for job hunting. Rigour, clean engineering and a clear write-up matter more than rank. Competition: `the-pokemon-company-ptcg-ai-battle-challenge-playground`, ending 2027-01-08 (swag only).

## Plan
1. **Game and API:** 60-card decks; opponent's hand, deck order and prizes are hidden. The bot returns its deck first, then option indexes; the official SDK has a search API for lookahead. Submit `.tar.gz` with `main.py` and `deck.csv`.
2. **Scoring and time:** win/loss/draw skill rating online, Bradley-Terry tournament at the end; 5 submissions a day, latest 2 tracked. The public simulator gives each bot 600 s per game (reset between games of a best-of-3); the hosted limit is unverified.
3. **Rules:** the public repo holds no card data, engine, deck lists or trained weights; bots run fully offline; code on GitHub is also shared on Kaggle; public examples use made-up data.
4. **Evaluation:** screen with 100-200 matches, confirm a frozen candidate on about 800 fresh ones (80% power for 50% vs 55%), against a fixed opponent panel as well as earlier versions; correct for multiple comparisons. Python seeds do not control the engine.
5. **Days 1-3:** harness, one frozen reference deck, random, rules and evaluation-function bots; measure search speed; package and test the submission early.
6. **Days 4-9:** one-step lookahead, then Monte Carlo rollouts over sampled hidden cards; full MCTS only if it beats cheaper search at equal compute. Decide on search by day 9; deck tests; failure analysis.
7. **Days 10-13:** tune weights from self-play; a small value model is optional (cost stated first); features freeze on day 13.
8. **Days 14-17:** confirmation runs, ablations, win rate vs compute chart, clean-room package test, README, LEARN.md and runnable notebook.
9. **Compute:** Mac for edits and quick tests; a personal Linux server (CPU, capped) or Kaggle CPU for heavy runs; Kaggle GPU at most 5 h/day; ask before using the server's GPU.
10. **Your OK still needed:** git push, creating a repo and any submission, including the early package test. 

## Competition rules the work must follow
Summarised from the Kaggle rules, evaluation and submission pages.
- Competition Data is used only for the competition and is not given to anyone who has not accepted the rules.
- No Pokémon Elements (card data, simulator, names, art) are published.
- No private sharing of competition code outside the team.
- Public sharing is allowed only if the code is also shared on the competition's Kaggle forum or notebooks, under an OSI-approved licence.
- External data and tools must be available to everyone at little or no cost. Open-source code must allow commercial use.
- Team size at most 5. At most 5 submissions a day, 2 final submissions.

- During a game the bot may not pull in or send out any outside information.
- Models trained on Pokémon material may not be used outside the competition.

## Checked after review
- The 600 s budget is restored between games (public `cabt.py`); the first draft said it covered the whole best-of-3.
- The official download includes `search_begin`, `search_step`, `search_end` and `search_release`.
- The Kaggle CLI gives the deadline as 2027-01-08 23:59:59, and lists the owner as entered.

## Not yet verified
- Whether the ladder uses the same time budget and best-of-3 as the public simulator.
- Submission size, RAM and CPU limits: the FAQ page shows unfilled template fields.
- Python version and libraries in the agent's runtime.
- Search speed, and whether search works inside a submission.
