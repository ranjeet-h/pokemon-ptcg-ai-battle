"""The learning notebook is written by hand; these tests keep it runnable and safe to publish."""

import json
from pathlib import Path

import pytest

NB_PATH = Path(__file__).resolve().parents[1] / "docs" / "LEARN.ipynb"

pytestmark = pytest.mark.skipif(not NB_PATH.exists(), reason="no learning notebook in this copy")


def test_every_code_cell_was_run_without_errors():
    code = [c for c in json.loads(NB_PATH.read_text())["cells"] if c["cell_type"] == "code"]
    assert code
    for cell in code:
        assert cell["execution_count"], "".join(cell["source"])[:80]
        assert all(o["output_type"] != "error" for o in cell["outputs"])


def test_notebook_is_safe_to_publish():
    text = NB_PATH.read_text()
    assert "/Users/" not in text
    assert "ranjeet" not in text.lower()
    assert "from src" not in text and "from cg" not in text  # it must not need the competition files
