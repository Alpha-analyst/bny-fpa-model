"""Build model/bny_fpa_model.xlsx: a driver-based BNY revenue and expense model.

Usage: python scripts/build_model.py
Every number on the calculation sheets is a live Excel formula that traces back to a
blue input on Inputs or Historicals.
"""

from __future__ import annotations

import re
from pathlib import Path

import model_data as d
from model_layout import EXPENSES, PNL, REVENUE, Row
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

OUT = Path(__file__).resolve().parent.parent / "model" / "bny_fpa_model.xlsx"

FONT = "Arial"
BLUE, BLACK, GREEN, WHITE = "0000FF", "000000", "008000", "FFFFFF"
YELLOW = PatternFill("solid", fgColor="FFFF00")
HEAD_FILL = PatternFill("solid", fgColor="1F3864")
SECTION_FILL = PatternFill("solid", fgColor="D9E1F2")
FCST_FILL = PatternFill("solid", fgColor="F2F2F2")
THIN = Side(style="thin", color="808080")

FORMATS = {
    "m": '#,##0;(#,##0);"-"',
    "bp": '0.00;(0.00);"-"',
    "pct": '0.0%;(0.0%);"-"',
    "pct2": '0.00%;(0.00%);"-"',
    "tn": '0.0;(0.0);"-"',
    "k": '#,##0;(#,##0);"-"',
    "dec1": '#,##0.0;(#,##0.0);"-"',
    "dollar": '$#,##0;($#,##0);"-"',
    "eps": '$0.00;($0.00);"-"',
}

HIST_COLS = ["C", "D", "E", "F", "G"]
FCST_COLS = ["H", "I", "J", "K", "L"]
FY_COLS = {"M": ("E", "H"), "N": ("I", "L")}  # FY2026E = 1Q26..4Q26E; FY2027E = 1Q27E..4Q27E
CALC_SHEETS = {"Revenue": REVENUE, "Expenses": EXPENSES, "P&L": PNL}
ALIAS = {"Rev": "Revenue", "Exp": "Expenses", "PL": "P&L", "Hist": "Historicals"}
FIRST_ROW = 5
TOKEN = re.compile(r"\{(?:(\w+)\.)?(\w+)(?:@(\w+))?\}")
LINK_ONLY = re.compile(r"^='[^']+'!\$?[A-Z]+\$?\d+$")


def font(color: str = BLACK, bold: bool = False, size: int = 10, italic: bool = False) -> Font:
    return Font(name=FONT, color=color, bold=bold, size=size, italic=italic)


def prev_col(col: str) -> str:
    return get_column_letter(ord(col) - ord("A"))


# ---------------------------------------------------------------- registry and resolver


def build_registry() -> dict[str, dict[str, int]]:
    """Assign every keyed row its sheet row number before anything is written."""
    reg: dict[str, dict[str, int]] = {}
    for sheet, rows in CALC_SHEETS.items():
        reg[sheet] = {r.key: FIRST_ROW + i for i, r in enumerate(rows) if r.key}
    reg["Historicals"] = {k: FIRST_ROW + i for i, k in enumerate(d.HIST)}
    annual_start = FIRST_ROW + len(d.HIST) + 2
    reg["Historicals"].update({k: annual_start + i for i, k in enumerate(d.ANNUAL)})
    reg["Inputs"] = {"scenario": 4, "basis": 5}
    reg["Inputs"].update({row[0]: 8 + i for i, row in enumerate(d.INPUTS)})
    guide_start = 8 + len(d.INPUTS) + 2
    reg["Inputs"].update({g[0]: guide_start + i for i, g in enumerate(d.GUIDANCE)})
    return reg


def resolve(template: str, sheet: str, col: str, reg: dict[str, dict[str, int]]) -> str:
    def sub(match: re.Match[str]) -> str:
        ref_sheet, key, mod = match.groups()
        if ref_sheet == "in":
            return f"'Inputs'!$F${reg['Inputs'][key]}"
        if ref_sheet == "sel":
            return f"'Inputs'!$C${reg['Inputs'][key]}"
        target = ALIAS.get(ref_sheet, sheet) if ref_sheet else sheet
        row = reg[target][key]
        prefix = "" if target == sheet else f"'{target}'!"
        refs = {
            None: f"{col}{row}",
            "p": f"{prev_col(col)}{row}",
            "last": f"$G${row}",
            "t4": f"$D${row}:$G${row}",
        }
        return prefix + refs[mod]

    return TOKEN.sub(sub, template)


def fy_formula(
    row: Row, col: str, r: int, reg: dict[str, dict[str, int]], sheet: str
) -> str | None:
    first, last = FY_COLS[col]
    if row.kind == "flow":
        return f"=SUM({first}{r}:{last}{r})"
    if row.kind == "stock":
        return f"={last}{r}"
    if row.kind == "avg":
        return f"=AVERAGE({first}{r}:{last}{r})"
    if row.kind == "ratio" and row.hist:
        return resolve(row.hist, sheet, col, reg)
    return None


# ---------------------------------------------------------------- shared writers


def title(ws, text: str, sub: str) -> None:
    ws["A1"] = text
    ws["A1"].font = font(bold=True, size=14)
    ws["A2"] = sub
    ws["A2"].font = font(italic=True, size=9, color="595959")


def head_row(ws, row: int, values: list[str]) -> None:
    for i, v in enumerate(values, start=1):
        c = ws.cell(row=row, column=i, value=v)
        c.font = font(WHITE, bold=True)
        c.fill = HEAD_FILL
        c.alignment = Alignment(horizontal="center" if i > 2 else "left", wrap_text=True)


def set_widths(ws, widths: dict[str, float]) -> None:
    for col, w in widths.items():
        ws.column_dimensions[col].width = w


def put(
    ws,
    ref: str,
    value,
    fmt: str | None = None,
    color: str = BLACK,
    bold: bool = False,
    fill: PatternFill | None = None,
) -> None:
    c = ws[ref]
    c.value = value
    c.font = font(color, bold)
    if fmt:
        c.number_format = FORMATS.get(fmt, fmt)
    if fill:
        c.fill = fill


def formula_color(formula: str) -> str:
    return GREEN if LINK_ONLY.match(formula) else BLACK


# ---------------------------------------------------------------- sheets


def write_calc_sheet(ws, sheet: str, rows: list[Row], reg: dict[str, dict[str, int]]) -> None:
    title(
        ws,
        f"BNY driver-based model: {sheet}",
        "$ millions unless stated. Actuals link to "
        "Historicals (green); forecasts are formulas off Inputs (scenario-selected).",
    )
    ws["C3"], ws["H3"], ws["M3"] = "Actual (SEC filings)", "Forecast", "Fiscal year"
    for ref in ("C3", "H3", "M3"):
        ws[ref].font = font(bold=True)
    head_row(
        ws,
        4,
        ["Line item", "Unit", *d.HIST_QUARTERS, *d.FCST_QUARTERS, "FY2026E", "FY2027E", "Notes"],
    )
    for i, row in enumerate(rows):
        write_calc_row(ws, sheet, row, FIRST_ROW + i, reg)
    set_widths(
        ws, {"A": 50, "B": 11, "O": 70, **{c: 11 for c in HIST_COLS + FCST_COLS + ["M", "N"]}}
    )
    ws.freeze_panes = "C5"


def write_calc_row(ws, sheet: str, row: Row, r: int, reg: dict[str, dict[str, int]]) -> None:
    if row.kind == "header":
        for col in range(1, 16):
            ws.cell(row=r, column=col).fill = SECTION_FILL
        put(ws, f"A{r}", row.label, bold=True)
        return
    put(ws, f"A{r}", row.label, bold=row.bold)
    put(ws, f"B{r}", row.unit)
    for col in HIST_COLS:
        tpl = f"='Historicals'!{col}{reg['Historicals'][row.key]}" if row.hist == "H" else row.hist
        if tpl:
            f = tpl if row.hist == "H" else resolve(tpl, sheet, col, reg)
            put(ws, f"{col}{r}", f, row.fmt, formula_color(f), row.bold)
    for col in FCST_COLS:
        f = resolve(row.fcst, sheet, col, reg)
        put(ws, f"{col}{r}", f, row.fmt, formula_color(f), row.bold, FCST_FILL)
    for col in FY_COLS:
        f = fy_formula(row, col, r, reg, sheet)
        if f:
            put(ws, f"{col}{r}", f, row.fmt, BLACK, row.bold)
    put(ws, f"O{r}", row.note)
    ws[f"O{r}"].font = font(italic=True, size=9, color="595959")
    if row.bold:
        for col in HIST_COLS + FCST_COLS + list(FY_COLS):
            ws[f"{col}{r}"].border = Border(top=THIN)


def write_historicals(ws, reg: dict[str, dict[str, int]]) -> None:
    title(
        ws,
        "Historicals: as reported in BNY's SEC filings",
        "Blue = hardcoded from the filing named in column H. Do not edit except to correct.",
    )
    head_row(ws, 4, ["Line item", "Unit", *d.HIST_QUARTERS, "Source"])
    for key, (label, unit, fmt, src, values) in d.HIST.items():
        r = reg["Historicals"][key]
        put(ws, f"A{r}", label)
        put(ws, f"B{r}", unit)
        for col, v in zip(HIST_COLS, values, strict=True):
            put(ws, f"{col}{r}", v, fmt, BLUE)
        put(ws, f"H{r}", src)
    r0 = min(reg["Historicals"][k] for k in d.ANNUAL) - 1
    head_row(ws, r0, ["Annual and cross-check values", "Unit", "Value", "", "", "", "", "Source"])
    for key, (label, value, src) in d.ANNUAL.items():
        r = reg["Historicals"][key]
        put(ws, f"A{r}", label)
        put(ws, f"B{r}", "$" if "eps" in key else "$m")
        put(ws, f"C{r}", value, "eps" if "eps" in key else "m", BLUE)
        put(ws, f"H{r}", src)
    set_widths(ws, {"A": 48, "B": 8, "H": 70, **{c: 11 for c in HIST_COLS}})
    ws.freeze_panes = "C5"


def write_inputs(ws, reg: dict[str, dict[str, int]]) -> None:
    title(
        ws,
        "Inputs and scenarios",
        "Change the yellow selectors. Blue cells are assumptions; "
        "column F feeds the model through CHOOSE on the scenario selector.",
    )
    put(ws, "A4", "Scenario (1 = Base, 2 = Bull, 3 = Bear)", bold=True)
    put(ws, "C4", 1, "0", BLUE, True, YELLOW)
    put(ws, "D4", '=CHOOSE($C$4,"Base","Bull","Bear")', bold=True)
    put(
        ws,
        "A5",
        "Asset Servicing AUC/A basis (1 = consolidated, 2 = Securities Services)",
        bold=True,
    )
    put(ws, "C5", 1, "0", BLUE, True, YELLOW)
    put(ws, "D5", '=CHOOSE($C$5,"Consolidated AUC/A","Segment AUC/A")', bold=True)
    for ref, rng in (("C4", '"1,2,3"'), ("C5", '"1,2"')):
        dv = DataValidation(type="list", formula1=rng, allow_blank=False)
        ws.add_data_validation(dv)
        dv.add(ref)
    head_row(ws, 7, ["Driver", "Unit", "Base", "Bull", "Bear", "Live", "Rationale"])
    for key, label, unit, fmt, base, bull, bear, note, is_key in d.INPUTS:
        r = reg["Inputs"][key]
        put(ws, f"A{r}", label)
        put(ws, f"B{r}", unit)
        for col, v in zip("CDE", (base, bull, bear), strict=True):
            put(ws, f"{col}{r}", v, fmt, BLUE, fill=YELLOW if is_key else None)
        put(ws, f"F{r}", f"=CHOOSE($C$4,C{r},D{r},E{r})", fmt, BLACK, True)
        put(ws, f"G{r}", note)
    g0 = min(reg["Inputs"][g[0]] for g in d.GUIDANCE) - 1
    head_row(
        ws,
        g0,
        ["FY2026 guidance (secondary-sourced, UNVERIFIED)", "Unit", "", "", "", "Value", "Note"],
    )
    for key, label, value, note in d.GUIDANCE:
        r = reg["Inputs"][key]
        put(ws, f"A{r}", label)
        put(ws, f"B{r}", "% y/y")
        put(ws, f"F{r}", value, "pct", BLUE)
        put(ws, f"G{r}", note)
    set_widths(ws, {"A": 62, "B": 9, "C": 10, "D": 10, "E": 10, "F": 10, "G": 90})
    ws.freeze_panes = "A8"


def write_pnl_extras(ws, reg: dict[str, dict[str, int]]) -> None:
    """FY2026E vs FY2025A vs guidance, and a revenue chart."""
    pl, hist, inp = reg["P&L"], reg["Historicals"], reg["Inputs"]
    r0 = FIRST_ROW + len(PNL) + 2
    head_row(
        ws,
        r0,
        [
            "FY2026E vs FY2025A vs guidance",
            "FY2025A",
            "FY2026E",
            "Growth",
            "Guide low",
            "Guide high",
            "Status",
        ],
    )
    lines = [
        ("Total revenue", hist["fy25_rev"], pl["total_rev"], "g_rev_lo", "g_rev_hi"),
        ("Net interest income", hist["fy25_nii"], pl["nii"], "g_nii", "g_nii"),
        ("Total noninterest expense", hist["fy25_exp"], pl["total_exp"], "g_exp_lo", "g_exp_hi"),
    ]
    for i, (label, h_row, p_row, lo, hi) in enumerate(lines, start=1):
        r = r0 + i
        put(ws, f"A{r}", label)
        put(ws, f"B{r}", f"='Historicals'!C{h_row}", "m", GREEN)
        put(ws, f"C{r}", f"=M{p_row}", "m")
        put(ws, f"D{r}", f"=C{r}/B{r}-1", "pct")
        band = 0.005 if lo == hi else 0.0
        put(ws, f"E{r}", f"='Inputs'!$F${inp[lo]}-{band}", "pct", GREEN if not band else BLACK)
        put(ws, f"F{r}", f"='Inputs'!$F${inp[hi]}+{band}", "pct", GREEN if not band else BLACK)
        put(ws, f"G{r}", f'=IF(D{r}<E{r},"Below",IF(D{r}>F{r},"Above","Within"))')
    r = r0 + len(lines) + 1
    put(ws, f"A{r}", "Operating leverage (revenue growth - expense growth)")
    put(ws, f"D{r}", f"=D{r0 + 1}-D{r0 + 3}", "pct")
    put(
        ws,
        f"A{r + 1}",
        "Guidance is reported ex-notable items and comes from secondary sources; "
        "this comparison uses reported figures, so treat it as indicative.",
    )
    ws[f"A{r + 1}"].font = font(italic=True, size=9, color="595959")
    add_revenue_chart(ws, pl["total_rev"], r + 3)


def add_revenue_chart(ws, rev_row: int, anchor_row: int) -> None:
    chart = BarChart()
    chart.title = "Total revenue by quarter ($m): actual 3Q25-3Q26, forecast 4Q26E-4Q27E"
    chart.y_axis.title = "$m"
    chart.add_data(
        Reference(ws, min_col=3, max_col=12, min_row=rev_row),
        from_rows=True,
        titles_from_data=False,
    )
    chart.set_categories(Reference(ws, min_col=3, max_col=12, min_row=4))
    chart.legend = None
    chart.roundedCorners = False
    chart.title.overlay = False
    chart.y_axis.title.overlay = False
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    chart.height, chart.width = 8, 22
    ws.add_chart(chart, f"A{anchor_row}")


def write_peers(ws) -> None:
    title(
        ws,
        "Peer comparison: custody / asset servicing fee rates, 3Q26",
        "Derived by this model: quarterly fees x 4 / period-end AUC/A. Not company-reported "
        "metrics. Denominators differ in scope; read the caveats before comparing.",
    )
    head_row(
        ws, 4, ["Measure", "Fees 3Q26 ($m)", "AUC/A ($bn)", "Annualised bp", "Source", "Caveat"]
    )
    for i, (label, fee, auca, src, caveat) in enumerate(d.PEERS, start=5):
        put(ws, f"A{i}", label)
        put(ws, f"B{i}", fee, "dec1", BLUE)
        put(ws, f"C{i}", auca, "dec1", BLUE)
        put(ws, f"D{i}", f"=B{i}*4*10/C{i}", "bp", bold=True)
        put(ws, f"E{i}", src)
        put(ws, f"F{i}", caveat)
        ws[f"F{i}"].alignment = Alignment(wrap_text=True, vertical="top")
    set_widths(ws, {"A": 52, "B": 14, "C": 14, "D": 14, "E": 40, "F": 95})


def check_rows(reg: dict[str, dict[str, int]]) -> list[tuple[str, str, str, str]]:
    """(description, model formula, reference formula, tolerance cell)."""
    rev, exp, pl, hist = reg["Revenue"], reg["Expenses"], reg["P&L"], reg["Historicals"]
    out = []
    for q, col in zip(d.HIST_QUARTERS, HIST_COLS, strict=True):
        out.append(
            (
                f"{q} total revenue: sum of driver lines = reported",
                f"='Revenue'!{col}{rev['total_rev']}",
                f"='Historicals'!{col}{hist['total_rev_rep']}",
                "$C$4",
            )
        )
        out.append(
            (
                f"{q} fee revenue: sum of segment lines = reported",
                f"='Revenue'!{col}{rev['fee_total']}",
                f"='Historicals'!{col}{hist['fee_total_rep']}",
                "$C$4",
            )
        )
        out.append(
            (
                f"{q} noninterest expense: sum of lines = reported",
                f"='Expenses'!{col}{exp['total_exp']}",
                f"='Historicals'!{col}{hist['total_exp_rep']}",
                "$C$4",
            )
        )
        out.append(
            (
                f"{q} net income to common: rebuilt = reported",
                f"='P&L'!{col}{pl['ni_common']}",
                f"='Historicals'!{col}{hist['ni_common_rep']}",
                "$C$4",
            )
        )
        out.append(
            (
                f"{q} diluted EPS: rebuilt = reported",
                f"='P&L'!{col}{pl['eps']}",
                f"='Historicals'!{col}{hist['eps_rep']}",
                "$C$5",
            )
        )
    out += [
        (
            "3Q26 NII = 10-Q XBRL",
            f"='Revenue'!G{rev['nii']}",
            f"='Historicals'!C{hist['q3_nii_10q']}",
            "$C$4",
        ),
        (
            "3Q26 noninterest expense = 10-Q XBRL",
            f"='Expenses'!G{exp['total_exp']}",
            f"='Historicals'!C{hist['q3_exp_10q']}",
            "$C$4",
        ),
        (
            "3Q26 net income to common = 10-Q XBRL",
            f"='P&L'!G{pl['ni_common']}",
            f"='Historicals'!C{hist['q3_nic_10q']}",
            "$C$4",
        ),
        (
            "3Q26 diluted EPS = 10-Q XBRL",
            f"='P&L'!G{pl['eps']}",
            f"='Historicals'!C{hist['q3_eps_10q']}",
            "$C$5",
        ),
        (
            "FY2025 revenue: 9M25 + 4Q25 = 10-K XBRL",
            f"='Historicals'!C{hist['nm25_rev']}+'Revenue'!D{rev['total_rev']}",
            f"='Historicals'!C{hist['fy25_rev']}",
            "$C$4",
        ),
    ]
    return out


def write_checks(ws, reg: dict[str, dict[str, int]]) -> None:
    title(
        ws,
        "Checks: tie-outs to BNY's SEC filings",
        "Every check must read PASS. A FAIL means a keying error or a broken formula.",
    )
    put(ws, "A4", "Tolerance, $m")
    put(ws, "C4", 0.5, "dec1", BLUE)
    put(ws, "A5", "Tolerance, EPS ($)")
    put(ws, "C5", 0.005, "0.000", BLUE)
    put(ws, "A6", "Overall status", bold=True)
    head_row(ws, 8, ["Check", "Model", "Reference (SEC)", "Difference", "Result"])
    rows = check_rows(reg)
    for i, (desc, model, ref, tol) in enumerate(rows, start=9):
        fmt = "0.00" if "EPS" in desc else "m"
        put(ws, f"A{i}", desc)
        put(ws, f"B{i}", model, fmt, formula_color(model))
        put(ws, f"C{i}", ref, fmt, formula_color(ref))
        put(ws, f"D{i}", f"=B{i}-C{i}", "0.000")
        put(ws, f"E{i}", f'=IF(ABS(D{i})<={tol},"PASS","FAIL")', bold=True)
    last = 8 + len(rows)
    put(
        ws,
        "C6",
        f'=IF(COUNTIF(E9:E{last},"FAIL")=0,"ALL PASS",COUNTIF(E9:E{last},"FAIL")&" FAIL")',
        bold=True,
    )
    set_widths(ws, {"A": 55, "B": 14, "C": 16, "D": 12, "E": 10})


def write_sources(ws) -> None:
    title(ws, "Sources", "Primary sources are BNY's own SEC filings. Guidance is secondary.")
    head_row(ws, 4, ["Document", "URL", "Used for"])
    for i, (doc, url, use) in enumerate(d.SOURCES, start=5):
        put(ws, f"A{i}", doc)
        put(ws, f"B{i}", url)
        ws[f"B{i}"].hyperlink = url
        put(ws, f"C{i}", use)
    set_widths(ws, {"A": 62, "B": 95, "C": 60})


COVER_LINES = [
    ("BNY driver-based FP&A model", "title"),
    (
        "Portfolio exercise built from public SEC filings. Not investment advice; not affiliated "
        "with BNY.",
        "sub",
    ),
    ("", None),
    ("What it does", "h"),
    (
        "Rebuilds BNY's revenue from volume x rate drivers by fee line, models expenses from "
        "headcount and cost drivers, and forecasts 4Q26E to 4Q27E under Base / Bull / Bear.",
        None,
    ),
    (
        "Only Asset Servicing uses AUC/A x fee rate. Each other fee line has its own driver "
        "(debt serviced, clearing accounts, payment volumes, collateral, AUM).",
        None,
    ),
    ("", None),
    ("How to use", "h"),
    ("Inputs!C4 picks the scenario; Inputs!C5 switches the Asset Servicing AUC/A basis.", None),
    ("Edit only blue cells. Checks!C6 must read ALL PASS.", None),
    ("", None),
    ("Colour legend", "h"),
    ("Blue text: hardcoded input or SEC figure", "blue"),
    ("Black text: formula", None),
    ("Green text: link to another sheet", "green"),
    ("Yellow fill: key assumption or selector", "yellow"),
    ("Grey fill: forecast period", "grey"),
    ("", None),
    ("Verification status", "h"),
    (
        "Verified: all historical figures tie to BNY's 3Q26 8-K (Ex 99.1 / 99.2), 3Q26 10-Q and "
        "FY2025 10-K XBRL (see Checks).",
        None,
    ),
    ("Derived: fee rates in bp, peer rates, provision for credit losses (historical).", None),
    ("UNVERIFIED: FY2026 guidance (secondary sources only).", None),
    ("Not yet reported: 4Q26 actuals (due January 2027).", None),
    ("", None),
    ("Sheets", "h"),
    ("Inputs | Historicals | Revenue | Expenses | P&L | Peers | Checks | Sources", None),
]


def write_cover(ws) -> None:
    styles = {
        "title": (font(bold=True, size=16), None),
        "sub": (font(italic=True, size=9), None),
        "h": (font(bold=True, size=11), None),
        "blue": (font(BLUE), None),
        "green": (font(GREEN), None),
        "yellow": (font(), YELLOW),
        "grey": (font(), FCST_FILL),
    }
    for i, (text, style) in enumerate(COVER_LINES, start=1):
        c = ws.cell(row=i, column=1, value=text)
        f, fill = styles.get(style, (font(), None))
        c.font = f
        if fill:
            c.fill = fill
    ws.column_dimensions["A"].width = 120


def build(path: Path = OUT) -> Path:
    reg = build_registry()
    wb = Workbook()
    write_cover(wb.active)
    wb.active.title = "Cover"
    write_inputs(wb.create_sheet("Inputs"), reg)
    write_historicals(wb.create_sheet("Historicals"), reg)
    for sheet, rows in CALC_SHEETS.items():
        write_calc_sheet(wb.create_sheet(sheet), sheet, rows, reg)
    write_pnl_extras(wb["P&L"], reg)
    write_peers(wb.create_sheet("Peers"))
    write_checks(wb.create_sheet("Checks"), reg)
    write_sources(wb.create_sheet("Sources"))
    wb.calculation.fullCalcOnLoad = True
    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


if __name__ == "__main__":
    print(f"Wrote {build()}")
