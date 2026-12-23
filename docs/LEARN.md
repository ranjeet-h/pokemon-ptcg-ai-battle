# Learning guide: what this project does, how it works, and how to repeat the method

This is the learning document for the project. It has three goals:
1. Explain the problem and what the project does.
2. Show how we reached the results, step by step, with real numbers and real mistakes.
3. Give you a method and a checklist for other problems.

The numbers come from `results/` and `docs/agent-log.md`. The last section lists the files.

## 0. How to read this guide

### Writing style
Short sentences and simple words, in the style of ASD-STE100 (Simplified Technical English). It was not checked against the official dictionary.

### If you are new
Read Section 1A first. It explains the basic ideas with very small examples. Every later section uses them. Section 17 is a list of terms.

### How to learn from it
1. Read a section.
2. Work through `docs/LEARN.ipynb`, the hands-on walkthrough of the same ideas.
3. Before you run a cell, write your guess. Then compare.
4. Change one number and run it again.
5. Answer "Check yourself" without looking. Answers are in Section 18.

The notebook uses a **made-up game**. It never uses competition material, so it can be shared.

## 1. The problem

### The card game, only what you need
- Two players. Each brings a **deck** of 60 cards.
- You put creatures on the table. One is **active** and fights. The others wait on the **bench**.
- You attach **energy** to a creature. An attack needs enough energy.
- When you knock out an opponent's creature, you take **prize** cards. Take all of yours and you win.
- You also lose if you have no creature left, or if you cannot draw a card.
- You cannot see the opponent's hand, the order of either deck, or the prize cards.

### What a bot does
The **simulator** is the program that runs the game. When your bot must act, the simulator gives it the visible board and a list of legal options. The bot answers with the numbers of the options it picks. A full game is a long chain of these small questions.

### The competition
Kaggle runs a ladder. You upload a program. It plays against other programs. Each win or loss changes your skill rating. There is no test file and no score to compute yourself. Only games.

### Why this is a good problem to learn from
- **Hidden information:** you must act without knowing everything.
- **Luck:** one game says almost nothing.
- **A time budget:** 600 seconds of thinking per game.
- **Two choices:** what deck to bring, and how to play it.

## 1A. The basic ideas (start here if you are new)

### 1A.1 A bot is a function
A bot takes a question (board and options) and returns an answer (option numbers). The simplest bot picks at random. Every better bot is the same function with more thought inside.

### 1A.2 A win rate is an estimate
Play 100 games and win 55. Is the bot better than its opponent? You do not know yet. The **true win rate** is what you would see after endless games. 55 of 100 is only an estimate of it.

### 1A.3 Confidence interval
A **95% confidence interval** is a range of true win rates that fit your result. We use the **Wilson interval**. For 55 of 100 it is about 45% to 64%. It includes 50%, so "better" is not proven. For 550 of 1,000 it is about 52% to 58%. Now it is.

### 1A.4 How many games you need
Small differences need many games. To tell 60% from 50% you need about 200 games. To tell 53% from 50% you need about 2,200. Halving the difference needs four times the games.

### 1A.5 Many comparisons make false discoveries
Compare two equal bots, and 1 time in 20 the result looks "significant" by luck. Compare 28 pairs, and you expect one or two such lucky results. **Holm's correction** makes the bar higher when you test many pairs.

### 1A.6 Randomness and seeds
A **seed** fixes a random generator, so a program repeats its choices. Our simulator does not let us fix its shuffles or coin flips. So we cannot replay a game. We compare bots with statistics.

### 1A.7 A score for each option
A **heuristic** is a rule of thumb. Here it gives every option a number, for example "a knock-out is worth 30 points". The bot picks the highest number. The numbers are called **weights**.

### 1A.8 Looking ahead
**Search** means: try a move in an imagined copy of the game, see what happens, then decide. It costs time. It works only if your idea of "what happens" is right.

### 1A.9 The tools
| Tool | What it is for |
|---|---|
| Python | All the code |
| NumPy | Fast arithmetic |
| uv | Installs the exact same packages on every machine (a **lockfile**) |
| pytest | Runs the automatic tests |
| Makefile | Short names for long commands, such as `make tournament` |
| Git | History of every change |

### Check yourself
1. You win 30 of 50 games. Is your bot surely better than 50%?
2. Why does a comparison of 28 pairs need a correction?

## 2. The project in one page

### The goal
Build bots one step at a time. Show, with intervals, whether each step is really better.

### The ladder
| Version | Idea in one line |
|---|---|
| v0 random | Any legal option |
| v1 rules | A fixed order: set up, then attack |
| v2 heuristic | A score for every option |
| v3 search | Guess the hidden cards and look ahead |
| v4 tuned | The computer finds better weights for v2 |
| v5 search + tuned | v3 with the v4 weights |
| v6 learned value | The judge of a position is learned from games |
| v7 play to end | Every imagined game is played to the end |

### The order of work
1. Read the rules of the competition.
2. Build the measuring tool.
3. Build simple bots.
4. Improve the deck and the weights.
5. Add search. Find out why it fails. Fix it.
6. Test on decks that nothing was tuned on.
7. Package, check in a clean environment, and write it down.

## 3. Step 1: understand the problem before you write code

### What
We read every page of the competition, and the code of the public simulator.

### Why
A wrong fact at the start makes every later step wrong.

### What the facts told us
- The thinking budget is 600 seconds per game, and it is restored for each game of a best-of-three.
- An illegal answer or a crash loses the game.
- The competition gives official functions for looking ahead. You must supply a guess for every hidden card.
- Card data and the simulator may not be given to people who did not join. So they are not in the public repository.
- Public competition code must be shared on Kaggle too, under an open licence.

### Check yourself
3. Why must you read the licence and data rules before you make a public repository?

### A mistake we made
The first plan said the 600 seconds covered a whole best-of-three. A second AI model reviewed the plan and read the simulator code: the budget is restored for every game. The plan was fixed before any search code was written.

## 4. Step 2: build the measuring tool first

### What
A **match runner**: it plays many games between two bots and reports the win rate with its interval.

### Why
Without it you cannot know if a change helps. With it, every later idea gets a fair answer in minutes.

### How we did it here
- Games run in parallel, one process per processor core.
- Games come in **blocks of four**. The blocks swap seats and swap who may choose to go first. So neither bot gets an edge from them.
- A crash, an illegal answer or a time-out loses the game, and is counted and reported.
- A draw counts as half a win.

### Mirror matches
Both bots play the **same deck**. Then only the pilot differs. If each bot used its own deck, you could not tell skill from cards.

### Speed matters
The same job (4,000 simple games) on three machines:

| Machine | Games per second |
|---|---|
| Laptop (Apple M4, 10 processes) | 1,905 |
| Personal server (Ryzen 7 4800H, 12 processes) | 1,429 |
| Free Kaggle CPU notebook (4 processes) | 221 |

The laptop figure is from a run of a few seconds. Long runs heat a laptop and slow it. We did not measure that.

### Check yourself
4. Bot A uses a strong deck and bot B a weak deck. A wins 70%. What did you learn about the bots?

## 5. Step 3: the first bots

### What
v0 picks at random. v1 follows fixed priorities. v2 gives every option a score from about forty weights.

### Why
You need a floor, and a simple bot that is easy to understand. A clever bot that cannot beat it is not clever.

### How we did it here
On the sample deck, 4,000 games each:

| Match | Win rate | 95% interval |
|---|---|---|
| rules vs random | 93.1% | 92.3 to 93.9 |
| heuristic vs random | 93.3% | 92.5 to 94.1 |
| heuristic vs rules | 51.3% | 49.7 to 52.8 |

### A disappointing result
The careful heuristic was not better than the simple rules. Most losses came from having no creature left in play. That often depends on what you happen to draw, not on how you play. So luck and the deck decided many games, and good play could not show.

### Lesson
When a better bot does not win more, ask what is deciding the games.

### Check yourself
5. Why is "beats random 93% of the time" a weak claim?

## 6. Step 4: choose the deck by self-play

### What
**Evolution:** keep a group of decks. Swap a few cards in the good ones. Let all of them play with the same bot. Keep the winners. Repeat.

### Why
There are about 1,400 cards. You cannot try every 60-card deck. Small random changes that are kept only when they win will climb.

### How we did it here
- Only the game's own rules decide which decks are legal.
- Both sides use the same bot, so only the decks differ.
- The survivors are measured again in every generation, so one lucky score cannot keep a weak deck.
- The first decks beat the sample deck 76% to 82% of the time.

### A trap
The best deck *for this bot* may not be the best deck for a stronger bot. The pilot is part of the measurement.

### Check yourself
6. Why do we measure the surviving decks again, instead of trusting their old score?

## 7. Step 5: tune the weights

### What
The **cross-entropy method**:
1. Draw many random sets of weights near the current set.
2. Let each set play many games.
3. Average the best fifth. That is the new current set.
4. Repeat.

### Why
The heuristic has about forty weights. A person cannot balance them by hand. This method needs no calculus. It needs only games.

### How we did it here
40 rounds on four decks. The tuned bot against the hand-set bot, 4,000 games per deck:

| Deck | Tuned wins |
|---|---|
| sample deck | 51.7% |
| evolved deck A | 81.8% |
| evolved deck B | 59.0% |
| evolved deck C | 72.0% |

### Tuning is not proof
These are the decks the weights were tuned on. A student who saw the exam questions also scores well. The honest test uses decks that were never used for tuning (Section 11).

### Check yourself
7. The tuned bot gains 30 points on deck A and 2 points on the sample deck. Give one possible reason.

## 8. Step 6: search when you cannot see everything

### What
**Determinization** means: make a guess for every hidden card, then pretend the guess is true and play forward. Do this several times. Choose the option with the best average.

### Why
The bot cannot see the opponent's hand. But it can list what the hand *could* be.

### How we did it here
- Our own unseen cards are our deck list minus everything we can see.
- For the opponent we use the cards they showed, and fill the rest from a guess called the **prior**.
- The search tries only the few options the heuristic likes best, plus the best attack.
- All options are tried on the **same guesses**. A lucky guess then helps every option equally.
- The search keeps the heuristic's choice unless another option is clearly better.
- A time limit stops the search. An unfinished round is thrown away, because it would favour the options tried first.

### A trap: the guess can be too good
In a mirror match, "the opponent has my deck" is exactly right. The search then knows the opponent's card list, which never happens in the competition. For the final tables the bot gets a guess that is wrong on purpose.

### Check yourself
8. Why must all options be tried on the same guessed cards?

## 9. Step 7: why search did not help, and the two fixes

### The position value
A look-ahead that stops early needs a judge: **who is winning now?** This judge is called a **position value**. We first wrote it by hand.

### What happened
Search with the hand-set value was not better than the tuned heuristic. Looking more often did not help: with more samples it was still 44% to 50% in our first tries.

### How to read that
Two kinds of error look alike in one game:
- **Noise:** the answer jumps around. More samples make it smaller.
- **Bias:** the answer is wrong in the same direction every time. More samples do not help.

If more compute does not help, suspect bias. It can even get worse: in the notebook, a judge with a sign error loses **more** often with more samples, because noise was hiding part of the error.

### Fix 1: learn the value
We played 60,000 games and saved positions with the final winner. **Logistic regression** then learns which features of the board go with winning.

| Value | Log loss (lower is better) | Accuracy |
|---|---|---|
| hand-set | 0.553 | 72.9% |
| learned | 0.483 | 75.4% |

**Log loss** punishes a confident wrong answer more than an unsure one.

The test positions came from games that were not used for learning. Positions of one game look alike. If they are on both sides of the split, the test is too easy.

### Fix 2: do not stop early
Play every imagined game to the end and count the wins. No judge is needed. The answer is noisy but not biased.

### The measurements
This was a quick test to choose a direction. Each row is against the tuned heuristic, 400 games, on two decks that the weights were tuned on, with a perfect guess of the opponent's deck. The final numbers on unseen decks are lower (Section 10).

| Search setting | Win rate | 95% interval | Seconds per game |
|---|---|---|---|
| hand value, 6 samples | 47.4% | 42.5 to 52.3 | 2.0 |
| learned value, 6 samples | 57.8% | 52.9 to 62.5 | 2.0 |
| learned value, 16 samples | 62.3% | 57.4 to 66.9 | 5.7 |
| play to the end, 16 samples | 74.5% | 70.0 to 78.5 | 26.8 |

### Do not read too much into small gaps
With 400 games the interval is about 5 points on each side. Two settings 3 points apart are not proven different.

### Check yourself
9. A search gets worse when you give it more time. Name one thing to check.
10. Why is the time budget part of the result?

### A mistake we made
One part of the hand-set value had its sign reversed: it rewarded the *opponent* for being close to winning. A second AI model found it in a code review. A test of one simple position would have found it too.

## 10. Step 8: change one thing at a time

### What
An **ablation** takes the final bot, removes or changes one part, and measures again.

### Why
If you change three things and the win rate goes up, you do not know which one helped. One of them may even hurt.

### How we did it here
The parts we test: the tuned weights, the learned value, playing to the end, the number of samples, the number of options tried, the margin, and knowing the opponent's deck. The full table is in the README.

### What we found
On unseen decks, against the tuned heuristic, about 400 games each:

| Change to the final bot | Win rate | Reading |
|---|---|---|
| none | 63.6% | the reference |
| knows the opponent's deck | 70.7% | information helps |
| hand-set weights | 45.5% | a large loss, but read the trap below |
| hand-set value | 65.4% | no difference: playing to the end rarely needs a judge |
| half the samples | 65.7% | no difference that we can measure |

### A trap: the opponent you imagine is the opponent you face
The search imagines the opponent with the tuned weights. In the ablations the real opponent **is** the tuned heuristic. So the search's picture of the opponent is perfect, and the tuned weights look more valuable than they would against a stranger. Against the hand-written heuristic, the final bot (73%) was only a little ahead of the first search bot (70%).

### Keep the bad results
A change that did not help is information. It tells the next person where not to look.

## 11. Step 9: test on things you did not tune on

### What
**Unseen decks**: decks built from card types that never took part in tuning the weights or learning the value.

### Why
Tuning fits the decks it sees. The competition will show your bot positions it never saw.

### How we did it here
Three decks of three energy types were evolved after all tuning, with the untuned bot. The main table in the README uses only these.

### Fit and overfit
**Overfitting** means: very good on what you trained on, and worse on new things. The cure is to measure on new things and report that number.

### Check yourself
11. You tune on deck A and test on deck A. What can you claim?

## 12. Step 10: make the work repeatable and safe

### What
Anyone with access to the competition can run the same steps and get close to the same numbers.

### The rules we followed, and why
- A lockfile fixes package versions.
- Every table has a config file that says exactly what was compared.
- Results are saved as files, and the README tables are filled from them by a script. Numbers are not typed by hand.
- Card data, deck lists and learned weights are **not** in the repository. The competition rules say so.
- The package is checked in a clean environment before any upload.
- Heavy runs go to a server, at low priority, because the server also runs other services.

### Check yourself
12. Why should a script fill the tables?

## 13. Step 11: get a second opinion

### What
A different AI model reviewed the plan, then the code.

### Why
The writer of a mistake often cannot see it. A fresh reader can.

### What the reviews found
- The time budget was misread.
- The evaluation needed a fixed set of opponents and unseen decks.
- One term of the hand-set value had the wrong sign.
- The search did not free its memory after an error.
- The time limit of the search was not checked inside a round.
- Games cut off by the move limit were not marked.
- The notebook did not contain all the code it needed.

### Check the reviewer too
A review is advice. Read each point, check it in the code, then decide.

## 14. The mistakes we made

| Mistake | How we saw it | Fix |
|---|---|---|
| Thought 600 s covered a whole match | Plan review | Read the simulator code |
| Expected the heuristic to beat the rules easily | 51.3% in 4,000 games | Looked at how games ended; changed decks |
| Sign reversed in the hand-set value | Code review | Fixed; later replaced by a learned value |
| Believed more samples would fix search | Win rate did not rise | Looked for bias, not noise |
| Screened search in mirror matches with a perfect guess | Reading the code while planning the final run | Final tables use a wrong guess on purpose |
| Package could not find its own files | It failed its first game in a clean environment | Use the path the code was loaded from |
| A crash would have been hidden by the safety fallback | Thinking about what "passed" proved | The check now reads the game logs for errors |
| Ablations used an opponent the search models perfectly | Comparing them with the ladder | Stated as a limit; next step is several opponent styles |

## 15. A checklist for your next problem

### Day 1: understand
- Read the rules, the data licence and the submission format.
- Write down how you will be scored.
- List what is hidden and what is random.

### Day 2: measure and baseline
- Build the measuring tool before any clever model.
- Build the simplest baseline. Then one better one.
- Put an interval on every result.

### Day 3 and after: improve
- Change one thing at a time.
- When a change does not help, find out why.
- Keep a set of cases that nothing was tuned on.

### Before you submit
- Run the package in a clean environment.
- Check time and memory limits.
- Write down what is not proven.

## 16. Exercises
1. Make the made-up game in the notebook last longer (a higher target). Does the order of the bots change?
2. Tune two numbers instead of one with the cross-entropy method.
3. Make the judge in the bias demo less wrong. How much of the gap returns?
4. Run the multiple-comparison demo with 100 pairs. How many false discoveries without correction?
5. In the hidden-card demo, give the search a wrong guess. What happens?

## 17. Terms

| Term | Meaning |
|---|---|
| ablation | Change one part of a system and measure the effect |
| baseline | A simple method that better methods must beat |
| bias | An error in the same direction every time |
| confidence interval | A range of true values that fit the data |
| cross-entropy method | Tuning by sampling, keeping the best, and repeating |
| determinization | Guess the hidden facts, then reason as if they were known |
| feature | One number that describes a situation |
| heuristic | A rule of thumb |
| Holm correction | A higher bar when many comparisons are made |
| lockfile | A list of exact package versions |
| log loss | A score for predicted probabilities; lower is better |
| logistic regression | A simple model that turns features into a probability |
| mirror match | Both sides use the same deck |
| Monte Carlo | Estimate by running many random trials |
| overfitting | Good on seen data, worse on new data |
| playout (rollout) | An imagined game played forward |
| prior | What you assume before you see evidence |
| self-play | A program that learns or is measured by playing itself |
| Wilson interval | A confidence interval for a win rate that behaves well near 0% and 100% |

## 18. Answers to "Check yourself"
1. No. The interval is about 46% to 72%.
2. Each test has a small chance to be a false alarm. With many tests, some false alarms are expected.
3. A public repository gives the files to everyone, including people who did not accept the rules. That cannot be undone.
4. Almost nothing. The deck and the pilot changed together.
5. Random is a very weak opponent. Many different bots reach that number.
6. A high score can be luck. A new measurement removes most of the luck.
7. On the sample deck, the deck itself may decide most games, so better choices change little.
8. So that the difference between options comes from the options, not from the guesses.
9. The judge of positions, or any other source of bias. Also check that the extra time is really used.
10. A method that wins but breaks the budget loses the game.
11. Only that the change helps on deck A.
12. Typed numbers go wrong and become old. A script copies what was measured.

## 19. Interview practice

### Tell the project in two minutes
"I built game bots for a hidden-information card game and measured each step. First the measuring tool, with intervals. Then random, rules and a scored heuristic. I tuned the weights and the decks by self-play. On unseen decks the final bot wins 73% against my hand-written heuristic. Search did not help at first. More samples did not fix it, so I looked for bias, and found the position judge was the problem. A learned judge helped, and playing imagined games to the end helped more. I tested on decks that nothing was tuned on."

### Questions you may get
- **How do you know the bot improved?** Head-to-head games, Wilson intervals, Holm correction, unseen decks.
- **Why not reinforcement learning with a neural network?** The budget was a CPU, and simple methods were not used up yet. Say what you would try next and what it would cost.
- **What did not work?** Search with a hand-written judge. Say how you found the cause.
- **What is not proven?** That the ranking holds against other competitors' bots: all measurements are against our own. Also, the last three steps of the ladder are only a few points each, and head to head they are within noise.

## 20. Where to look

| File | What is in it |
|---|---|
| `src/play.py`, `src/arena.py`, `src/stats.py` | One game, many games, the statistics |
| `bots/heuristic_bot.py` | The scores and weights |
| `bots/search_bot.py`, `bots/hidden.py` | Search and the guesses |
| `bots/value.py`, `src/train_value.py` | The position value, by hand and learned |
| `src/tune.py`, `src/deckopt.py` | Weight tuning and deck evolution |
| `src/tournament.py`, `src/sweep.py`, `src/failures.py` | Ladder, ablations, losses |
| `docs/agent-log.md` | What happened, in order |
