#!/bin/sh
# Every measurement behind the README, in order. About 4 to 5 hours on 12 worker processes.
set -e
W="${WORKERS:-12}"
TUNED="weights=models/weights.json"
FINAL="search:$TUNED,value_weights=models/value.json,prior=decks/ref.csv,horizon=game,n_det=16"
for name in ladder ladder-tuning-decks; do
  uv run python -m src.tournament --config "configs/$name.json" --out "results/$name.json" --workers "$W"
done
for name in ablations compute; do
  uv run python -m src.sweep --config "configs/$name.json" --out "results/$name.json" --workers "$W"
done
uv run python -m src.failures --a "$FINAL" --b "heuristic:$TUNED" --decks h4,h5,h7 --games 1200 --workers "$W"
# which of the three strongest decks suits the final bot best
uv run python -m src.deckmatch --decks e4_r2,e6_r2,e1_r2 --pilot "$FINAL" --games 200 --workers "$W" \
  --out results/deckmatch-final.json
echo ALL-FINAL-RUNS-DONE
