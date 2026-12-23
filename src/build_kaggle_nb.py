"""Build the public Kaggle notebook that carries this repository's code.

The competition asks that publicly shared code also be shared on Kaggle. The notebook
writes every source file, runs a small ladder on the attached competition data and prints
win rates only. It holds no card data, deck lists or trained weights.

    python -m src.build_kaggle_nb
"""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "notebooks/kaggle"
REPO = "https://github.com/ranjeet-h/pokemon-ptcg-ai-battle"
COMPETITION = "the-pokemon-company-ptcg-ai-battle-challenge-playground"


def cell(kind: str, source: str) -> dict:
    base = {"cell_type": kind, "metadata": {}, "source": source.rstrip("\n").splitlines(keepends=True)}
    if kind == "code":
        base |= {"execution_count": None, "outputs": []}
    return base


def sources() -> list[Path]:
    """Every file of code in the repository, so that nothing is public on GitHub only."""
    patterns = ("bots/*.py", "src/*.py", "scripts/*.py", "scripts/*.sh", "submission/*.py", "tests/*.py",
                "configs/*.json", "docs/LEARN.ipynb", "Makefile", "pyproject.toml", "LICENSE", "NOTICE")
    return [f for pattern in patterns for f in sorted(ROOT.glob(pattern))]


INTRO = f"""# A measured bot ladder for PTCG AI Battle

Game-playing bots built step by step (random, rules, weighted heuristic, Monte Carlo search,
tuned weights, a learned position value), where every "better" comes with a win rate and a 95% interval.

Full write-up, results and charts: [{REPO}]({REPO}). Code licence: MIT.

This notebook writes the code, then runs a small version of the experiments on Kaggle's CPU.
The full experiments used many more games, so numbers here are noisier."""

SETUP = """import glob, os, pathlib
api = glob.glob('/kaggle/input/**/cg/api.py', recursive=True)
os.environ['PTCG_SDK'] = str(pathlib.Path(api[0]).parents[1])
# Work outside /kaggle/working, so decks and trained weights are never saved with the notebook.
work = pathlib.Path('/tmp/ptcg')
for d in ('bots', 'src', 'scripts', 'submission', 'tests', 'configs', 'docs', 'decks', 'models', 'results'):
    (work / d).mkdir(parents=True, exist_ok=True)
os.chdir(work)
WORKERS = os.cpu_count()"""

LADDER = """!python -m src.arena --a rules --b random --games 2000 --workers {WORKERS} 2>/dev/null | head -1
!python -m src.arena --a heuristic --b rules --games 2000 --workers {WORKERS} 2>/dev/null | head -1
!python -m src.arena --a search --b heuristic --games 400 --workers {WORKERS} 2>/dev/null | head -1"""

DECKS = """# Evolve a deck by self-play (short version), then see how much the deck alone is worth.
!python -m src.deckopt --etype 6 --name evolved --start ref --generations 20 --workers {WORKERS}
!python -m src.arena --a heuristic --b heuristic --deck-a evolved --deck-b ref --games 2000 --workers {WORKERS} 2>/dev/null | head -1"""

TUNE = """# Tune the heuristic's weights on the two decks (short version), then test on fresh games.
!python -m src.tune --decks ref,evolved --generations 20 --out models/weights.json --workers {WORKERS}
!python -m src.arena --a heuristic:weights=models/weights.json --b heuristic --deck-a evolved --games 2000 --workers {WORKERS} 2>/dev/null | head -1"""

SEARCH = """# Learn the position value (short version), then search by playing imagined games to the end.
!python -m src.train_value --decks ref,evolved --games 8000 --pilot heuristic:weights=models/weights.json --workers {WORKERS} --out models/value.json
!python -m src.arena --a search:weights=models/weights.json,value_weights=models/value.json,horizon=game,n_det=8 --b heuristic:weights=models/weights.json --deck-a evolved --games 200 --workers {WORKERS} 2>/dev/null | head -1"""


def build() -> Path:
    cells = [cell("markdown", INTRO), cell("code", SETUP), cell("markdown", "## The code")]
    cells += [cell("code", f"%%writefile {f.relative_to(ROOT)}\n{f.read_text()}") if f.read_text().strip()
              else cell("code", f"!touch {f.relative_to(ROOT)}") for f in sources()]
    for title, code in (("## The bot ladder", LADDER), ("## Deck evolution", DECKS),
                        ("## Weight tuning", TUNE), ("## Learned value and deeper search", SEARCH)):
        cells += [cell("markdown", title), cell("code", code)]
    nb = {"cells": cells, "nbformat": 4, "nbformat_minor": 5,
          "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
                       "language_info": {"name": "python"}}}
    for i, c in enumerate(nb["cells"]):
        c["id"] = f"cell-{i}"
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "ptcg-bot-ladder.ipynb"
    path.write_text(json.dumps(nb, indent=1) + "\n")
    meta = {"id": "ranjeetharishchandre/ptcg-measured-bot-ladder", "title": "PTCG measured bot ladder",
            "code_file": path.name, "language": "python", "kernel_type": "notebook", "is_private": False,
            "enable_gpu": False, "enable_internet": False, "competition_sources": [COMPETITION],
            "dataset_sources": [], "kernel_sources": [], "model_sources": []}
    (OUT / "kernel-metadata.json").write_text(json.dumps(meta, indent=1) + "\n")
    return path


if __name__ == "__main__":
    print(build())
