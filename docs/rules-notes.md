# Competition notes

Read from the Kaggle pages with the Kaggle CLI on 2026-12-22, and from the public
`kaggle-environments` package. Kaggle's pages are the authority. Card text and the full game
rules are deliberately not repeated here (they are Pokémon material).

## The game, in brief
A two-player card game with 60-card decks. Each player has one active Pokémon and a bench,
attaches energy to pay for attacks, and takes "prize" cards for knock-outs. A game ends when
a player takes all their prizes, has no Pokémon left in play, or cannot draw at the start of
a turn. The opponent's hand, both deck orders and face-down prizes are hidden.

The simulator's card pool: 1,431 cards (1,196 Pokémon, 210 trainer cards, 25 energy cards)
and 1,755 attacks.

## Bot interface
- The agent is a Python function that receives a dictionary and returns a list of integers.
- First call (`select` is null): return the 60 card ids of the deck.
- Later calls: `select` lists the legal options with `minCount` and `maxCount`; return option
  indexes. `current` is the visible state, `logs` the events since the last call.
- `search_begin_input` lets the agent run lookahead with the official search functions, after
  it supplies a guess for every hidden card.
- An illegal answer or a crash loses the game.

## Time and machine limits
- Public simulator: 600 seconds per agent, restored for each game of a best-of-3; `actTimeout`
  is 0, so all thinking time counts against it.
- **Not confirmed for the hosted ladder.** The FAQ page shows unfilled template fields for
  submission size, RAM and CPU.

## Submission and scoring
- A `.tar.gz` with `main.py` and `deck.csv` at the top level.
- Each new submission first plays a validation game against itself.
- At most 5 submissions a day; the latest 2 are tracked; up to 2 final selections.
- Skill rating starting at 600, updated from win, loss or draw only. After the deadline
  (2027-01-08 23:59 UTC) games continue for about two weeks, then a Bradley-Terry
  tournament sets the final standings.

## Rules that shape this repository
| Rule | What we do |
|---|---|
| Competition data may not reach non-participants | Simulator, card data and deck lists are git-ignored |
| No Pokémon material may be published | No card names, text or images; bots read card numbers at run time |
| Models trained on Pokémon material stay in the competition | Tuned weights are kept in `models/`, not published |
| Publicly shared competition code must also be shared on Kaggle, under an OSI licence | MIT licence, matching public Kaggle notebook |
| No private code sharing outside a team | Solo entry |
| External data and tools must be free or cheap for everyone | Only open-source Python packages |
| No network traffic during a game | The agent is self-contained |
| Team of at most 5 | Solo |
