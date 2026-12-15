"""Recalculate the workbook with the `formulas` engine (no Excel or LibreOffice needed).

Usage: python scripts/verify_model.py [path.xlsx] [scenario]
Prints formula errors, the Checks status and headline outputs.
"""

from __future__ import annotations

import sys
from pathlib import Path

import formulas
from openpyxl import load_workbook

DEFAULT = Path(__file__).resolve().parent.parent / "model" / "bny_fpa_model.xlsx"
ERRORS = ("#REF!", "#NAME?", "#VALUE!", "#DIV/0!", "#N/A", "#NUM!", "#NULL!")


def calculate(path: Path, scenario: int = 1, basis: int = 1) -> dict[str, object]:
    """Return {"SHEET!A1": value} for every cell, with the selectors overridden."""
    model = formulas.ExcelModel().loads(str(path)).finish()
    book = path.name
    inputs = {f"'[{book}]INPUTS'!C4": scenario, f"'[{book}]INPUTS'!C5": basis}
    solution = model.calculate(inputs=inputs)
    values: dict[str, object] = {}
    for key, ranges in solution.items():
        sheet_cell = key.split("]", 1)[-1].replace("'", "")
        value = getattr(ranges, "value", ranges)
        if getattr(value, "shape", None) == (1, 1):
            values[sheet_cell] = value[0, 0]
        elif not hasattr(value, "shape"):
            values[sheet_cell] = value
    return values


def formula_cells(path: Path) -> list[str]:
    wb = load_workbook(path)
    out = []
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    out.append(f"{ws.title.upper()}!{c.coordinate}")
    return out


def errors(values: dict[str, object], cells: list[str]) -> list[str]:
    bad = []
    for cell in cells:
        v = values.get(cell)
        if v is None or str(v) in ERRORS or "Error" in type(v).__name__:
            bad.append(f"{cell}={v}")
    return bad


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    scenario = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    values = calculate(path, scenario)
    cells = formula_cells(path)
    bad = errors(values, cells)
    print(f"formulas: {len(cells)}  errors: {len(bad)}")
    for b in bad[:20]:
        print("  ", b)
    print("Checks status:", values.get("CHECKS!C6"))
    return 1 if bad or values.get("CHECKS!C6") != "ALL PASS" else 0


if __name__ == "__main__":
    sys.exit(main())
