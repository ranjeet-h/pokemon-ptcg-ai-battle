"""Build ``dist/submission.tar.gz`` exactly as the competition asks.

    python scripts/package.py --config configs/submission.json
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import decks, engine


def add_bytes(tar: tarfile.TarFile, name: str, data: bytes) -> None:
    info = tarfile.TarInfo(name)
    info.size = len(data)
    tar.addfile(info, io.BytesIO(data))


def build(config_path: Path, out: Path) -> Path:
    config = json.loads(config_path.read_text())
    kwargs = dict(config.get("kwargs", {}))
    for key in ("weights", "value_weights"):
        if isinstance(kwargs.get(key), str):
            kwargs[key] = json.loads((ROOT / kwargs[key]).read_text())
    if isinstance(kwargs.get("prior"), str):
        kwargs["prior"] = decks.load(kwargs["prior"])
    deck = decks.load(config["deck"])
    out.parent.mkdir(parents=True, exist_ok=True)

    def clean(info: tarfile.TarInfo):
        if "__pycache__" in info.name or info.name.endswith(".pyc"):
            return None
        info.uid = info.gid = 0
        info.uname = info.gname = ""
        return info

    with tarfile.open(out, "w:gz") as tar:
        tar.add(ROOT / "submission/main.py", "main.py", filter=clean)
        add_bytes(tar, "deck.csv", ("\n".join(map(str, deck)) + "\n").encode())
        add_bytes(tar, "config.json", json.dumps({"bot": config["bot"], "kwargs": kwargs, "seed": config.get("seed", 0)}).encode())
        tar.add(ROOT / "bots", "bots", filter=clean)
        tar.add(engine.sdk_dir() / "cg", "cg", filter=clean)
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", type=Path, default=ROOT / "configs/submission.json")
    p.add_argument("--out", type=Path, default=ROOT / "dist/submission.tar.gz")
    args = p.parse_args()
    path = build(args.config, args.out)
    print(path, f"{path.stat().st_size / 1e6:.2f} MB")
