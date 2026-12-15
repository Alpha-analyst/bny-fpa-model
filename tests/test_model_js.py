"""Run the Node test that holds web/js/model.js to the workbook's recalculated values."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_js_engine_matches_workbook() -> None:
    result = subprocess.run(["node", "--test", "tests/js/model.test.mjs"], cwd=ROOT,
                            capture_output=True, text=True, timeout=120, check=False)
    assert result.returncode == 0, result.stdout + result.stderr
