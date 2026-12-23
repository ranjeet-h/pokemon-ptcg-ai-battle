#!/bin/sh
# Three decks of energy types that no weight or value model ever saw, for the final evaluation.
set -e
for e in 4 5 7; do
  uv run python -m src.deckopt --etype "$e" --name "h$e" --generations 20 --seed 77 \
    --foes ref --pilot heuristic --workers "${WORKERS:-12}"
done
