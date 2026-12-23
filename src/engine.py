"""Locate the competition SDK (``cg``) and put it on ``sys.path``.

The simulator is competition data, so it is not part of this repository. Download it
with the Kaggle CLI (see README) or point ``PTCG_SDK`` at a folder that holds ``cg/``.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SDK = ROOT / "data/raw/sample_submission/sample_submission/sample_submission"


def sdk_dir() -> Path:
    path = Path(os.environ.get("PTCG_SDK") or DEFAULT_SDK)
    if not (path / "cg").is_dir():
        raise FileNotFoundError(f"No 'cg' simulator under {path}. See README, 'Reproduce'.")
    return path


def setup() -> Path:
    path = sdk_dir()
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
    return path
