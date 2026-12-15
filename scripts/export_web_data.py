"""Export model inputs for the web app, and golden outputs from the Excel model.

Usage:  python scripts/export_web_data.py
Writes:
  web/data/model.json           inputs, historicals, row layout, peers, sources (from model_data.py)
  tests/fixtures/golden.json    every calculated cell of the workbook, recalculated by the
                                `formulas` engine for 3 scenarios x 2 AUC/A bases. The web app's
                                JavaScript engine is tested against this file.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import build_model as bm
import model_data as d
import verify_model as vm
from model_layout import EXPENSES, PNL, REVENUE

ROOT = Path(__file__).resolve().parent.parent
WEB_DATA = ROOT / "web" / "data" / "model.json"
GOLDEN = ROOT / "tests" / "fixtures" / "golden.json"
COLS = bm.HIST_COLS + bm.FCST_COLS + list(bm.FY_COLS)
SHEETS = {"revenue": ("Revenue", REVENUE), "expenses": ("Expenses", EXPENSES), "pnl": ("P&L", PNL)}


def layout() -> dict[str, list[dict]]:
    return {name: [{"key": r.key, "label": r.label, "unit": r.unit, "kind": r.kind, "fmt": r.fmt,
                    "note": r.note, "bold": r.bold} for r in rows]
            for name, (_, rows) in SHEETS.items()}


def model_json() -> dict:
    return {
        "quarters": list(d.HIST_QUARTERS + d.FCST_QUARTERS),
        "hist": {k: {"label": v[0], "unit": v[1], "source": v[3], "values": list(v[4])}
                 for k, v in d.HIST.items()},
        "annual": {k: {"label": v[0], "value": v[1], "source": v[2]} for k, v in d.ANNUAL.items()},
        "inputs": [{"key": k, "label": lab, "unit": u, "fmt": f, "values": [b, bu, be],
                    "note": n, "key_assumption": ka}
                   for k, lab, u, f, b, bu, be, n, ka in d.INPUTS],
        "guidance": [{"key": k, "label": lab, "value": v, "note": n}
                     for k, lab, v, n in d.GUIDANCE],
        "peers": [{"label": lab, "fee": fee, "auca": auca, "source": src, "caveat": cav}
                  for lab, fee, auca, src, cav in d.PEERS],
        "sources": [{"doc": doc, "url": url, "use": use} for doc, url, use in d.SOURCES],
        "layout": layout(),
    }


def clean(v: object) -> float | str | None:
    if v is None or isinstance(v, str):
        return v
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def golden_case(path: Path, scenario: int, basis: int, reg: dict) -> dict:
    values = vm.calculate(path, scenario, basis)
    out: dict = {}
    for name, (sheet, rows) in SHEETS.items():
        out[name] = {r.key: [clean(values.get(f"{sheet.upper()}!{c}{reg[sheet][r.key]}"))
                             for c in COLS] for r in rows if r.key}
    n_checks = len(bm.check_rows(reg))
    out["checks"] = [[clean(values.get(f"CHECKS!{c}{9 + i}")) for c in "BCE"]
                     for i in range(n_checks)]
    out["peers"] = [clean(values.get(f"PEERS!D{5 + i}")) for i in range(len(d.PEERS))]
    return out


def main() -> None:
    WEB_DATA.parent.mkdir(parents=True, exist_ok=True)
    WEB_DATA.write_text(json.dumps(model_json(), indent=1))
    reg = bm.build_registry()
    with tempfile.TemporaryDirectory() as tmp:  # leave the committed workbook untouched
        path = bm.build(Path(tmp) / "bny_fpa_model.xlsx")
        golden = {f"s{s}b{b}": golden_case(path, s, b, reg) for s in (1, 2, 3) for b in (1, 2)}
    golden["check_labels"] = [c[0] for c in bm.check_rows(reg)]
    GOLDEN.parent.mkdir(parents=True, exist_ok=True)
    GOLDEN.write_text(json.dumps(golden))
    print(f"Wrote {WEB_DATA} and {GOLDEN}")


if __name__ == "__main__":
    main()
