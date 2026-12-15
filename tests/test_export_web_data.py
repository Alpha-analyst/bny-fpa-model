"""The web app's data and golden fixture must stay in step with the workbook source."""

from __future__ import annotations

import json
from pathlib import Path

import build_model as bm
import export_web_data as ex
import pytest


def test_committed_model_json_is_current() -> None:
    committed = json.loads(ex.WEB_DATA.read_text())
    assert committed == json.loads(json.dumps(ex.model_json()))


def test_golden_base_case_matches_fresh_recalculation(tmp_path: Path) -> None:
    path = bm.build(tmp_path / "model.xlsx")
    fresh = json.loads(json.dumps(ex.golden_case(path, 1, 1, bm.build_registry())))
    committed = json.loads(ex.GOLDEN.read_text())["s1b1"]
    assert fresh.keys() == committed.keys()
    assert [row[2] for row in fresh["checks"]] == ["PASS"] * 30
    for section in ("revenue", "expenses", "pnl"):
        for key, values in committed[section].items():
            for got, want in zip(fresh[section][key], values, strict=True):
                assert got == (None if want is None else pytest.approx(want, rel=1e-9)), key


def test_main_writes_both_files_without_touching_the_workbook(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    workbook = ex.ROOT / "model" / "bny_fpa_model.xlsx"
    before = workbook.read_bytes()
    monkeypatch.setattr(ex, "WEB_DATA", tmp_path / "web" / "model.json")
    monkeypatch.setattr(ex, "GOLDEN", tmp_path / "fixtures" / "golden.json")
    monkeypatch.setattr(ex, "golden_case", lambda path, s, b, reg: {"case": [s, b]})
    ex.main()
    golden = json.loads((tmp_path / "fixtures" / "golden.json").read_text())
    assert sorted(k for k in golden if k.startswith("s")) == [f"s{s}b{b}" for s in (1, 2, 3)
                                                             for b in (1, 2)]
    assert len(golden["check_labels"]) == 30
    assert json.loads((tmp_path / "web" / "model.json").read_text())["quarters"][0] == "3Q25"
    assert workbook.read_bytes() == before


def test_clean_normalises_cell_values() -> None:
    assert ex.clean(None) is None
    assert ex.clean("PASS") == "PASS"
    assert ex.clean(3) == 3.0
    assert ex.clean(object()) is None
