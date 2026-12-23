#!/bin/sh
# The whole project in the order it was run, after `make data`. About half a day on 12 worker processes.
# The simulator cannot be seeded and the deck search is random, so numbers will differ a little.
set -e
export WORKERS="${WORKERS:-12}"
TUNED="weights=models/weights.json"
TRAIN="ref,e2_r1,e3_r1,e6_r1"

# the sample deck, as a named file: the final search uses it as its guess of the opponent's deck
mkdir -p decks models
cp "${PTCG_SDK:-data/raw/sample_submission/sample_submission/sample_submission}/deck.csv" decks/ref.csv

# 1. first round of decks, hand-set bot on both sides
for e in 2 3 6; do
  uv run python -m src.deckopt --etype "$e" --name "e${e}_r1" --generations 30 --workers "$WORKERS"
done
# 2. tune the heuristic's weights
uv run python -m src.tune --decks "$TRAIN" --generations 40 --population 48 --games 480 \
  --workers "$WORKERS" --out models/weights.json
# 3. second round of decks for all eight energy types, tuned bot on both sides
for e in 6 3 2 1 4 5 7 8; do
  start=""
  [ -f "decks/e${e}_r1.csv" ] && start="e${e}_r1"
  uv run python -m src.deckopt --etype "$e" --name "e${e}_r2" --generations 20 --seed 2 --start "$start" \
    --foes e2_r1,e3_r1,e6_r1 --pilot "heuristic:$TUNED" --workers "$WORKERS"
done
# 4. learn the position value
uv run python -m src.train_value --decks "$TRAIN" --pilot "heuristic:$TUNED" --games 60000 \
  --workers "$WORKERS" --out models/value.json
# 5. decks nothing was tuned on
sh scripts/holdout_decks.sh
# 6. every deck against every other
uv run python -m src.deckmatch --pilot "heuristic:$TUNED" --games 2000 --workers "$WORKERS" \
  --decks "$TRAIN,e1_r2,e2_r2,e3_r2,e4_r2,e5_r2,e6_r2,e7_r2,e8_r2"
# 7. ladder, ablations, compute, failures, final deck check
sh scripts/final_runs.sh
uv run python -m src.report
