"""Row layout of the calculation sheets.

Formula templates use tokens resolved by build_model.resolve():
  {key}          same sheet, same column
  {key@p}        same sheet, previous column
  {key@last}     same sheet, 3Q26 column (absolute)
  {key@t4}       same sheet, trailing four actual quarters 4Q25:3Q26 (absolute range)
  {Sheet.key...} the same, on another sheet (Rev, Exp, PL, Hist)
  {in.key}       the live (scenario-selected) value on Inputs
  {sel.key}      a selector cell on Inputs
hist = "H" links the row to the same key on Historicals.
kind sets the FY columns: flow (sum), stock (period-end), avg, ratio (reuse hist formula), none.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Row:
    key: str | None
    label: str
    unit: str = ""
    hist: str | None = None
    fcst: str | None = None
    kind: str = "none"
    fmt: str = "m"
    note: str = ""
    bold: bool = False


def header(text: str) -> Row:
    return Row(None, text, kind="header")


def grow(key: str, rate: str) -> str:
    return f"={{{key}@p}}*(1+{{in.{rate}}})"


def runrate(key: str, adj: str | None = None) -> str:
    base = f"AVERAGE({{{key}@t4}})"
    return f"={base}*(1+{{in.{adj}}})" if adj else f"={base}"


REVENUE: list[Row] = [
    header("Volume and rate drivers"),
    Row(
        "auca_consol",
        "AUC/A, consolidated (period-end)",
        "$tn",
        "H",
        grow("auca_consol", "auca_g"),
        "stock",
        "tn",
    ),
    Row(
        "auca_seg",
        "AUC/A, Securities Services segment",
        "$tn",
        "H",
        grow("auca_seg", "auca_g"),
        "stock",
        "tn",
    ),
    Row(
        "as_rate_consol",
        "Asset Servicing fee rate on consolidated AUC/A",
        "bp ann.",
        "={as_fee}*4/({auca_consol}*100)",
        "={as_rate_consol@last}*(1+{in.as_rate_chg})",
        fmt="bp",
        note="Your basis (~0.8bp).",
    ),
    Row(
        "as_rate_seg",
        "Asset Servicing fee rate on segment AUC/A",
        "bp ann.",
        "={as_fee}*4/({auca_seg}*100)",
        "={as_rate_seg@last}*(1+{in.as_rate_chg})",
        fmt="bp",
        note="Better-matched denominator (~1.1bp).",
    ),
    Row(
        "debt_serv",
        "Total debt serviced (period-end)",
        "$tn",
        "H",
        grow("debt_serv", "debt_g"),
        "stock",
        "tn",
    ),
    Row(
        "is_rate",
        "Issuer Services fee rate on debt serviced",
        "bp ann.",
        "={is_fee}*4/({debt_serv}*100)",
        "=SUM({is_fee@t4})/AVERAGE({debt_serv@t4})/100*(1+{in.other_rate_chg})",
        fmt="bp",
        note="Forecast uses the trailing-4Q rate: depositary receipt fees are seasonal.",
    ),
    Row(
        "clear_accts",
        "Active clearing accounts",
        "000s",
        "H",
        grow("clear_accts", "accts_g"),
        "stock",
        "k",
    ),
    Row(
        "ws_rate",
        "Pershing revenue per clearing account",
        "$ ann.",
        "={ws_fee}*4000/{clear_accts}",
        "={ws_rate@last}*(1+{in.other_rate_chg})",
        fmt="dollar",
    ),
    Row(
        "pay_vol",
        "Average daily USD payment volumes",
        "#",
        "H",
        grow("pay_vol", "payvol_g"),
        "avg",
        "k",
    ),
    Row(
        "pt_rate",
        "Payments & Trade fee per average daily payment",
        "$ per qtr",
        "={pt_fee}*1000000/{pay_vol}",
        "={pt_rate@last}*(1+{in.other_rate_chg})",
        fmt="dollar",
    ),
    Row(
        "collat", "Average collateral balances", "$bn", "H", grow("collat", "collat_g"), "avg", "k"
    ),
    Row(
        "cc_rate",
        "Clearance & Collateral fee rate on collateral",
        "bp ann.",
        "={cc_fee}*40/{collat}",
        "={cc_rate@last}*(1+{in.other_rate_chg})",
        fmt="bp",
    ),
    Row(
        "aum",
        "Assets under management (period-end)",
        "$bn",
        "H",
        grow("aum", "aum_g"),
        "stock",
        "k",
    ),
    Row(
        "im_rate",
        "Investment management fee rate on AUM",
        "bp ann.",
        "={im_fee}*40/{aum}",
        "={im_rate@last}*(1+{in.other_rate_chg})",
        fmt="bp",
    ),
    Row("aiea", "Average interest-earning assets", "$m", "H", grow("aiea", "aiea_g"), "avg", "k"),
    Row(
        "nim",
        "Net interest margin",
        "%",
        "H",
        "={in.nim}",
        fmt="pct2",
        note="Reported NIM; historical NII is reported, not recomputed.",
    ),
    header("Securities Services fees ($m)"),
    Row(
        "as_fee",
        "Asset Servicing",
        "$m",
        "H",
        "=CHOOSE({sel.basis},{auca_consol}*100*{as_rate_consol}/4,{auca_seg}*100*{as_rate_seg}/4)",
        "flow",
        note="AUC/A x fee rate. Basis switch on Inputs.",
    ),
    Row("is_fee", "Issuer Services", "$m", "H", "={debt_serv}*100*{is_rate}/4", "flow"),
    Row("ss_fx", "Foreign exchange revenue", "$m", "H", runrate("ss_fx", "fx_adj"), "flow"),
    Row("ss_other", "Other fees", "$m", "H", runrate("ss_other"), "flow"),
    Row(
        "ss_total",
        "Securities Services fees",
        "$m",
        "=SUM({as_fee}:{ss_other})",
        "=SUM({as_fee}:{ss_other})",
        "flow",
        bold=True,
    ),
    header("Market & Wealth Services fees ($m)"),
    Row(
        "ws_fee", "Pershing / Wealth Solutions", "$m", "H", "={clear_accts}*{ws_rate}/4000", "flow"
    ),
    Row("pt_fee", "Payments & Trade", "$m", "H", "={pay_vol}*{pt_rate}/1000000", "flow"),
    Row("cc_fee", "Clearance & Collateral Management", "$m", "H", "={collat}*{cc_rate}/40", "flow"),
    Row("mws_fx", "Foreign exchange revenue", "$m", "H", runrate("mws_fx", "fx_adj"), "flow"),
    Row("mws_other", "Other fees", "$m", "H", runrate("mws_other"), "flow"),
    Row(
        "mws_total",
        "Market & Wealth Services fees",
        "$m",
        "=SUM({ws_fee}:{mws_other})",
        "=SUM({ws_fee}:{mws_other})",
        "flow",
        bold=True,
    ),
    header("Investment & Wealth Management fees ($m)"),
    Row("im_fee", "Investment management fees", "$m", "H", "={aum}*{im_rate}/40", "flow"),
    Row("perf_fee", "Performance fees", "$m", "H", runrate("perf_fee"), "flow"),
    Row("dist_fee", "Distribution & servicing fees", "$m", "H", runrate("dist_fee"), "flow"),
    Row("iwm_other", "Other fees", "$m", "H", runrate("iwm_other"), "flow"),
    Row(
        "iwm_total",
        "Investment & Wealth Management fees",
        "$m",
        "=SUM({im_fee}:{iwm_other})",
        "=SUM({im_fee}:{iwm_other})",
        "flow",
        bold=True,
    ),
    header("Consolidated revenue ($m)"),
    Row("other_seg_fee", "Other segment fees", "$m", "H", runrate("other_seg_fee"), "flow"),
    Row(
        "fee_total",
        "Total fee revenue",
        "$m",
        "={ss_total}+{mws_total}+{iwm_total}+{other_seg_fee}",
        "={ss_total}+{mws_total}+{iwm_total}+{other_seg_fee}",
        "flow",
        bold=True,
    ),
    Row("inv_other", "Investment and other revenue", "$m", "H", runrate("inv_other"), "flow"),
    Row(
        "nii",
        "Net interest income",
        "$m",
        "H",
        "={aiea}*{nim}/4",
        "flow",
        note="Average interest-earning assets x NIM / 4.",
    ),
    Row(
        "total_rev",
        "Total revenue",
        "$m",
        "={fee_total}+{inv_other}+{nii}",
        "={fee_total}+{inv_other}+{nii}",
        "flow",
        bold=True,
    ),
]

EXPENSES: list[Row] = [
    header("Drivers"),
    Row("fte", "Full-time employees (period-end)", "#", "H", grow("fte", "fte_g"), "stock", "k"),
    Row(
        "cost_fte",
        "Staff cost per FTE",
        "$000 per qtr",
        "={staff}*1000/{fte}",
        grow("cost_fte", "wage_g"),
        fmt="dec1",
    ),
    Row(
        "subcust_pct",
        "Sub-custodian & clearing as % of Asset Servicing fees",
        "%",
        "={subcust}/{Rev.as_fee}",
        "=SUM({subcust@t4})/SUM({Rev.as_fee@t4})",
        fmt="pct",
        note="Forecast holds the trailing-4Q ratio.",
    ),
    Row(
        "dist_pct",
        "Distribution expense as % of investment management fees",
        "%",
        "={dist_exp}/{Rev.im_fee}",
        "=SUM({dist_exp@t4})/SUM({Rev.im_fee@t4})",
        fmt="pct",
    ),
    header("Noninterest expense ($m)"),
    Row("staff", "Staff", "$m", "H", "={fte}*{cost_fte}/1000", "flow", note="FTE x cost per FTE."),
    Row("software", "Software and equipment", "$m", "H", grow("software", "software_g"), "flow"),
    Row(
        "prof",
        "Professional, legal and other purchased services",
        "$m",
        "H",
        grow("prof", "prof_g"),
        "flow",
    ),
    Row("subcust", "Sub-custodian and clearing", "$m", "H", "={subcust_pct}*{Rev.as_fee}", "flow"),
    Row("occupancy", "Net occupancy", "$m", "H", runrate("occupancy"), "flow"),
    Row("dist_exp", "Distribution and servicing", "$m", "H", "={dist_pct}*{Rev.im_fee}", "flow"),
    Row("bizdev", "Business development", "$m", "H", runrate("bizdev"), "flow"),
    Row("bank_assess", "Bank assessment charges", "$m", "H", runrate("bank_assess"), "flow"),
    Row("amort", "Amortization of intangible assets", "$m", "H", runrate("amort"), "flow"),
    Row("other_exp", "Other", "$m", "H", runrate("other_exp"), "flow"),
    Row(
        "total_exp",
        "Total noninterest expense",
        "$m",
        "=SUM({staff}:{other_exp})",
        "=SUM({staff}:{other_exp})",
        "flow",
        bold=True,
    ),
    Row(
        "exp_per_fte",
        "Expense per FTE (annualised)",
        "$000",
        "={total_exp}*4000/{fte}",
        "={total_exp}*4000/{fte}",
        fmt="k",
    ),
]

PNL: list[Row] = [
    header("Income statement ($m)"),
    Row("fee_rev", "Total fee revenue", "$m", "={Rev.fee_total}", "={Rev.fee_total}", "flow"),
    Row(
        "inv_other",
        "Investment and other revenue",
        "$m",
        "={Rev.inv_other}",
        "={Rev.inv_other}",
        "flow",
    ),
    Row("nii", "Net interest income", "$m", "={Rev.nii}", "={Rev.nii}", "flow"),
    Row(
        "total_rev",
        "Total revenue",
        "$m",
        "={Rev.total_rev}",
        "={Rev.total_rev}",
        "flow",
        bold=True,
    ),
    Row(
        "provision",
        "Provision for credit losses",
        "$m",
        "={Hist.total_rev_rep}-{Hist.total_exp_rep}-{Hist.pretax}",
        "={in.provision}",
        "flow",
        note="Historical value derived: revenue - expense - pre-tax income.",
    ),
    Row(
        "total_exp",
        "Total noninterest expense",
        "$m",
        "={Exp.total_exp}",
        "={Exp.total_exp}",
        "flow",
    ),
    Row(
        "pretax",
        "Income before income taxes",
        "$m",
        "={total_rev}-{provision}-{total_exp}",
        "={total_rev}-{provision}-{total_exp}",
        "flow",
        bold=True,
    ),
    Row(
        "tax", "Provision for income taxes", "$m", "={Hist.tax}", "={pretax}*{in.tax_rate}", "flow"
    ),
    Row("ni", "Net income", "$m", "={pretax}-{tax}", "={pretax}-{tax}", "flow"),
    Row(
        "nci",
        "Net (income) loss attributable to NCI",
        "$m",
        "={Hist.nci}",
        "=0",
        "flow",
        note="Consolidated fund noise; forecast nil.",
    ),
    Row(
        "pref",
        "Preferred stock dividends",
        "$m",
        "={Hist.pref}",
        runrate("pref"),
        "flow",
        note="Lumpy by quarter; forecast at trailing-4Q average.",
    ),
    Row(
        "ni_common",
        "Net income applicable to common shareholders",
        "$m",
        "={ni}+{nci}+{pref}",
        "={ni}+{nci}+{pref}",
        "flow",
        bold=True,
    ),
    Row(
        "dil_shares",
        "Average diluted common shares",
        "000s",
        "={Hist.dil_shares}",
        grow("dil_shares", "share_g"),
        "avg",
        "k",
    ),
    Row(
        "eps",
        "Diluted EPS",
        "$",
        "={ni_common}*1000/{dil_shares}",
        "={ni_common}*1000/{dil_shares}",
        "ratio",
        "eps",
        bold=True,
    ),
    header("Ratios"),
    Row(
        "tax_rate", "Effective tax rate", "%", "={tax}/{pretax}", "={tax}/{pretax}", "ratio", "pct"
    ),
    Row(
        "fee_mix",
        "Fee revenue share of total revenue",
        "%",
        "={fee_rev}/{total_rev}",
        "={fee_rev}/{total_rev}",
        "ratio",
        "pct",
    ),
    Row(
        "margin",
        "Pre-tax margin",
        "%",
        "={pretax}/{total_rev}",
        "={pretax}/{total_rev}",
        "ratio",
        "pct",
    ),
    Row(
        "eff",
        "Efficiency ratio (expense / revenue)",
        "%",
        "={total_exp}/{total_rev}",
        "={total_exp}/{total_rev}",
        "ratio",
        "pct",
    ),
]
