"""Tests for the BNY model: source-data integrity, formula plumbing and recalculated outputs."""

from __future__ import annotations

import sys
from pathlib import Path

import build_model as bm
import model_data as d
import pytest
import verify_model as vm
from model_layout import Row

# ---------------------------------------------------------------- source data integrity


def _q(key: str, i: int) -> float:
    return d.HIST[key][4][i]


@pytest.mark.parametrize("i", range(5))
def test_segment_fee_lines_sum_to_reported_fee_revenue(i: int) -> None:
    lines = [
        "as_fee",
        "is_fee",
        "ss_fx",
        "ss_other",
        "ws_fee",
        "pt_fee",
        "cc_fee",
        "mws_fx",
        "mws_other",
        "im_fee",
        "perf_fee",
        "dist_fee",
        "iwm_other",
        "other_seg_fee",
    ]
    assert sum(_q(k, i) for k in lines) == _q("fee_total_rep", i)


@pytest.mark.parametrize("i", range(5))
def test_expense_lines_sum_to_reported_expense(i: int) -> None:
    lines = [
        "staff",
        "software",
        "prof",
        "subcust",
        "occupancy",
        "dist_exp",
        "bizdev",
        "bank_assess",
        "amort",
        "other_exp",
    ]
    assert sum(_q(k, i) for k in lines) == _q("total_exp_rep", i)


@pytest.mark.parametrize("i", range(5))
def test_revenue_bridge_and_income_bridge(i: int) -> None:
    assert _q("fee_total_rep", i) + _q("inv_other", i) + _q("nii", i) == _q("total_rev_rep", i)
    assert _q("pretax", i) - _q("tax", i) == _q("ni_rep", i)
    assert _q("ni_rep", i) + _q("nci", i) + _q("pref", i) == _q("ni_common_rep", i)


def test_user_supplied_q3_figures_match_source_data() -> None:
    assert _q("total_rev_rep", 4) == 5676
    assert _q("fee_total_rep", 4) == 4078
    assert _q("nii", 4) == 1423
    assert _q("nim", 4) == pytest.approx(0.0143)
    assert _q("auca_consol", 4) == 63.4
    assert round(_q("aum", 4) / 1000, 1) == 2.2
    assert d.ANNUAL["fy25_rev"][1] == 20080


def test_every_input_has_three_scenarios_and_a_rationale() -> None:
    for key, label, _unit, fmt, base, bull, bear, note, _k in d.INPUTS:
        assert fmt in bm.FORMATS, key
        assert all(isinstance(v, (int, float)) for v in (base, bull, bear)), key
        assert label and note, key


# ---------------------------------------------------------------- formula plumbing


@pytest.fixture(scope="module")
def reg() -> dict[str, dict[str, int]]:
    return bm.build_registry()


def test_registry_rows_are_unique_per_sheet(reg: dict[str, dict[str, int]]) -> None:
    for sheet, rows in reg.items():
        assert len(set(rows.values())) == len(rows), sheet


def test_resolve_handles_every_token_form(reg: dict[str, dict[str, int]]) -> None:
    r_as, r_auca = reg["Revenue"]["as_fee"], reg["Revenue"]["auca_consol"]
    assert bm.resolve("={as_fee}", "Revenue", "H", reg) == f"=H{r_as}"
    assert bm.resolve("={auca_consol@p}", "Revenue", "H", reg) == f"=G{r_auca}"
    assert bm.resolve("={as_fee@last}", "Revenue", "J", reg) == f"=$G${r_as}"
    assert bm.resolve("=SUM({as_fee@t4})", "Revenue", "H", reg) == f"=SUM($D${r_as}:$G${r_as})"
    assert bm.resolve("={Rev.as_fee}", "Expenses", "H", reg) == f"='Revenue'!H{r_as}"
    assert bm.resolve("={in.nim}", "Revenue", "H", reg) == f"='Inputs'!$F${reg['Inputs']['nim']}"
    assert bm.resolve("{sel.basis}", "Revenue", "H", reg) == "'Inputs'!$C$5"


def test_fy_formula_by_kind(reg: dict[str, dict[str, int]]) -> None:
    def fy(kind: str, col: str = "M", hist: str | None = None) -> str | None:
        return bm.fy_formula(Row("x", "x", kind=kind, hist=hist), col, 9, reg, "P&L")

    assert fy("flow") == "=SUM(E9:H9)"
    assert fy("flow", "N") == "=SUM(I9:L9)"
    assert fy("stock") == "=H9"
    assert fy("avg", "N") == "=AVERAGE(I9:L9)"
    assert fy("ratio", hist="={tax}/{pretax}") == (f"=M{reg['P&L']['tax']}/M{reg['P&L']['pretax']}")
    assert fy("none") is None


def test_formula_color_marks_pure_links_green() -> None:
    assert bm.formula_color("='Historicals'!C5") == bm.GREEN
    assert bm.formula_color("='Revenue'!H5*2") == bm.BLACK


# ---------------------------------------------------------------- recalculated workbook


@pytest.fixture(scope="module")
def built(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return bm.build(tmp_path_factory.mktemp("model") / "bny_fpa_model.xlsx")


@pytest.fixture(scope="module")
def scenarios(built: Path) -> dict[int, dict[str, object]]:
    return {s: vm.calculate(built, s) for s in (1, 2, 3)}


def _v(
    values: dict[str, object], sheet: str, key: str, col: str, reg: dict[str, dict[str, int]]
) -> float:
    return float(values[f"{sheet.upper()}!{col}{reg[sheet][key]}"])


def test_no_formula_errors_and_all_checks_pass(
    built: Path, scenarios: dict[int, dict[str, object]]
) -> None:
    cells = vm.formula_cells(built)
    assert len(cells) > 900
    for values in scenarios.values():
        assert vm.errors(values, cells) == []
        assert values["CHECKS!C6"] == "ALL PASS"


def test_historical_columns_rebuild_reported_q3(
    scenarios: dict[int, dict[str, object]], reg: dict[str, dict[str, int]]
) -> None:
    base = scenarios[1]
    assert _v(base, "Revenue", "total_rev", "G", reg) == pytest.approx(5676)
    assert _v(base, "P&L", "eps", "G", reg) == pytest.approx(2.34, abs=0.005)
    assert _v(base, "Revenue", "as_rate_consol", "G", reg) == pytest.approx(0.797, abs=0.001)
    assert _v(base, "Revenue", "as_rate_seg", "G", reg) == pytest.approx(1.102, abs=0.001)


def test_scenarios_are_ordered_bull_base_bear(
    scenarios: dict[int, dict[str, object]], reg: dict[str, dict[str, int]]
) -> None:
    eps = [_v(scenarios[s], "P&L", "eps", "N", reg) for s in (2, 1, 3)]
    rev = [_v(scenarios[s], "P&L", "total_rev", "N", reg) for s in (2, 1, 3)]
    assert eps == sorted(eps, reverse=True)
    assert rev == sorted(rev, reverse=True)


def test_base_case_sits_inside_revenue_and_nii_guidance(
    scenarios: dict[int, dict[str, object]], reg: dict[str, dict[str, int]]
) -> None:
    base = scenarios[1]
    rev_growth = _v(base, "P&L", "total_rev", "M", reg) / d.ANNUAL["fy25_rev"][1] - 1
    nii_growth = _v(base, "P&L", "nii", "M", reg) / d.ANNUAL["fy25_nii"][1] - 1
    assert 0.12 <= rev_growth <= 0.13
    assert nii_growth == pytest.approx(0.15, abs=0.005)


def test_basis_switch_keeps_asset_servicing_fee_consistent(
    built: Path, scenarios: dict[int, dict[str, object]], reg: dict[str, dict[str, int]]
) -> None:
    segment = vm.calculate(built, 1, basis=2)
    for col in bm.FCST_COLS:
        assert _v(segment, "Revenue", "as_fee", col, reg) == pytest.approx(
            _v(scenarios[1], "Revenue", "as_fee", col, reg)
        )


def test_peer_rates_match_derived_values(scenarios: dict[int, dict[str, object]]) -> None:
    rates = [round(float(scenarios[1][f"PEERS!D{r}"]), 2) for r in range(5, 10)]
    assert rates == [0.80, 1.10, 1.01, 1.64, 1.10]


def test_verify_main_returns_zero(built: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["verify_model.py", str(built), "1"])
    assert vm.main() == 0
