# Heavy targets are meant for a multi-core machine. From the laptop: `make sync SERVER=user@host`.
UV ?= uv
RUN = $(UV) run python -m
GAMES ?= 1000
WORKERS ?= $(shell nproc 2>/dev/null || echo 4)
SERVER ?= user@your-server
REMOTE ?= ptcg-ai-battle
A ?= search
B ?= heuristic

.PHONY: setup data test eval tournament package sync learn

setup:
	$(UV) sync

data:  ## needs accepted competition rules and a logged-in Kaggle CLI
	mkdir -p data/raw
	kaggle competitions download the-pokemon-company-ptcg-ai-battle-challenge-playground -p data/raw
	cd data/raw && unzip -oq *.zip

test:
	$(UV) run pytest -q

eval:  ## make eval A=search B=heuristic GAMES=800
	$(RUN) src.arena --a $(A) --b $(B) --games $(GAMES) --workers $(WORKERS) --out results/eval/$(A)_vs_$(B).json

tournament:  ## every bot version against every earlier one, on the unseen decks (hours; use many cores)
	$(RUN) src.tournament --config configs/ladder.json --out results/ladder.json --workers $(WORKERS)
	$(RUN) src.tournament --config configs/ladder-tuning-decks.json --out results/ladder-tuning-decks.json --workers $(WORKERS)
	$(RUN) src.sweep --config configs/ablations.json --out results/ablations.json --workers $(WORKERS)
	$(RUN) src.sweep --config configs/compute.json --out results/compute.json --workers $(WORKERS)
	$(RUN) src.report

learn:  ## re-run docs/LEARN.ipynb in place (made-up game, no competition data)
	$(UV) run jupyter execute --inplace docs/LEARN.ipynb

package:  ## dist/submission.tar.gz; check it with scripts/check_package.py in a clean environment
	$(UV) run python scripts/package.py --config configs/submission.json

sync:  ## push code, SDK and private decks/weights to your own compute machine
	ssh $(SERVER) 'mkdir -p -m 700 $(REMOTE)'
	rsync -az --exclude .venv --exclude .git --exclude __pycache__ --exclude '*.zip' --exclude '*.pdf' \
	  --exclude results ./ $(SERVER):$(REMOTE)/
