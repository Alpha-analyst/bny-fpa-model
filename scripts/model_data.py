"""Source data and assumptions for the BNY FP&A model.

Every historical number here was keyed from BNY's own SEC filings (see SOURCES).
Quarter order everywhere is oldest to newest: 3Q25, 4Q25, 1Q26, 2Q26, 3Q26.
"""

from __future__ import annotations

HIST_QUARTERS = ("3Q25", "4Q25", "1Q26", "2Q26", "3Q26")
FCST_QUARTERS = ("4Q26E", "1Q27E", "2Q27E", "3Q27E", "4Q27E")

ER = "8-K Ex 99.1 (earnings release), acc. 0001390777-26-000104"
FS = "8-K Ex 99.2 (financial supplement), acc. 0001390777-26-000104"

# key: (label, unit, number format, source, values 3Q25..3Q26)
HIST: dict[str, tuple[str, str, str, str, tuple[float, ...]]] = {
    # Reported totals (used by Checks)
    "total_rev_rep": ("Total revenue (reported)", "$m", "m", ER, (5081, 5179, 5409, 5698, 5676)),
    "fee_total_rep": (
        "Total fee revenue (reported)",
        "$m",
        "m",
        ER,
        (3637, 3698, 3768, 4036, 4078),
    ),
    "total_exp_rep": (
        "Total noninterest expense (reported)",
        "$m",
        "m",
        ER,
        (3236, 3360, 3400, 3439, 3489),
    ),
    "pretax": ("Income before income taxes", "$m", "m", ER, (1852, 1845, 2016, 2267, 2186)),
    "tax": ("Provision for income taxes", "$m", "m", ER, (395, 376, 386, 475, 499)),
    "ni_rep": ("Net income (reported)", "$m", "m", FS, (1457, 1469, 1630, 1792, 1687)),
    "nci": ("Net (income) loss attributable to NCI", "$m", "m", FS, (-12, -8, 2, -31, 3)),
    "pref": ("Preferred stock dividends", "$m", "m", FS, (-106, -34, -70, -65, -82)),
    "ni_common_rep": (
        "Net income applicable to common (reported)",
        "$m",
        "m",
        FS,
        (1339, 1427, 1562, 1696, 1608),
    ),
    "eps_rep": ("Diluted EPS (reported)", "$", "eps", ER, (1.88, 2.02, 2.24, 2.45, 2.34)),
    "dil_shares": (
        "Average diluted common shares",
        "000s",
        "k",
        FS,
        (712854, 705140, 698164, 692223, 686913),
    ),
    # Revenue lines by segment
    "as_fee": ("Asset Servicing fees", "$m", "m", FS, (1129, 1146, 1170, 1209, 1264)),
    "is_fee": ("Issuer Services fees", "$m", "m", FS, (313, 331, 278, 463, 449)),
    "ss_fx": ("Securities Services FX revenue", "$m", "m", FS, (143, 142, 196, 203, 171)),
    "ss_other": ("Securities Services other fees", "$m", "m", FS, (73, 68, 74, 77, 78)),
    "ws_fee": ("Pershing / Wealth Solutions fees", "$m", "m", FS, (520, 518, 544, 551, 554)),
    "pt_fee": ("Payments & Trade fees", "$m", "m", FS, (214, 212, 220, 224, 232)),
    "cc_fee": ("Clearance & Collateral Mgmt fees", "$m", "m", FS, (398, 417, 430, 453, 464)),
    "mws_fx": ("Market & Wealth Services FX revenue", "$m", "m", FS, (31, 28, 36, 34, 31)),
    "mws_other": ("Market & Wealth Services other fees", "$m", "m", FS, (70, 65, 70, 71, 72)),
    "im_fee": ("Investment management fees", "$m", "m", FS, (776, 793, 785, 793, 802)),
    "perf_fee": ("Performance fees", "$m", "m", FS, (6, 14, 1, 3, 2)),
    "dist_fee": ("Distribution & servicing fees", "$m", "m", FS, (69, 69, 70, 71, 70)),
    "iwm_other": ("IWM other fees", "$m", "m", FS, (-78, -84, -83, -87, -84)),
    "other_seg_fee": ("Other segment fees", "$m", "m", FS, (-27, -21, -23, -29, -27)),
    "inv_other": ("Investment and other revenue", "$m", "m", ER, (208, 135, 271, 216, 175)),
    "nii": ("Net interest income", "$m", "m", ER, (1236, 1346, 1370, 1446, 1423)),
    # Volume drivers
    "auca_consol": (
        "AUC/A, consolidated (period-end)",
        "$tn",
        "tn",
        ER,
        (57.8, 59.3, 59.4, 62.6, 63.4),
    ),
    "auca_seg": (
        "AUC/A, Securities Services segment",
        "$tn",
        "tn",
        FS,
        (41.5, 42.7, 42.7, 45.3, 45.9),
    ),
    "debt_serv": (
        "Total debt serviced (period-end)",
        "$tn",
        "tn",
        FS,
        (14.5, 14.8, 15.0, 15.2, 15.4),
    ),
    "clear_accts": (
        "Active clearing accounts (Pershing)",
        "000s",
        "k",
        FS,
        (8387, 8487, 8601, 8730, 8832),
    ),
    "pay_vol": (
        "Average daily USD payment volumes",
        "#",
        "k",
        FS,
        (246286, 258080, 257960, 260275, 257345),
    ),
    "collat": ("Average collateral balances", "$bn", "k", FS, (7275, 7453, 7783, 8199, 8263)),
    "aum": ("Assets under management (period-end)", "$bn", "k", ER, (2142, 2178, 2126, 2226, 2187)),
    "aiea": (
        "Average interest-earning assets",
        "$m",
        "k",
        FS,
        (374493, 387289, 396310, 397635, 396504),
    ),
    "nim": (
        "Net interest margin (reported)",
        "%",
        "pct2",
        ER,
        (0.0131, 0.0138, 0.0138, 0.0145, 0.0143),
    ),
    "fte": ("Full-time employees (period-end)", "#", "k", ER, (49200, 48100, 47200, 46500, 46600)),
    # Expense lines
    "staff": ("Staff", "$m", "m", ER, (1745, 1812, 1888, 1785, 1805)),
    "software": ("Software and equipment", "$m", "m", ER, (542, 565, 556, 569, 593)),
    "prof": (
        "Professional, legal and other purchased services",
        "$m",
        "m",
        ER,
        (404, 429, 388, 441, 474),
    ),
    "subcust": ("Sub-custodian and clearing", "$m", "m", ER, (141, 139, 151, 162, 168)),
    "occupancy": ("Net occupancy", "$m", "m", ER, (140, 143, 123, 143, 141)),
    "dist_exp": ("Distribution and servicing (expense)", "$m", "m", ER, (68, 73, 73, 76, 78)),
    "bizdev": ("Business development", "$m", "m", ER, (45, 71, 50, 68, 58)),
    "bank_assess": ("Bank assessment charges", "$m", "m", ER, (6, -22, 24, 32, 27)),
    "amort": ("Amortization of intangible assets", "$m", "m", ER, (12, 11, 9, 10, 9)),
    "other_exp": ("Other expense", "$m", "m", ER, (133, 139, 138, 153, 136)),
}

XBRL_10K = "10-K FY2025 XBRL, acc. 0001390777-26-000033 (filed 2026-02-25)"
XBRL_10Q = "10-Q 3Q26 XBRL, acc. 0001390777-26-000120 (filed 2026-10-30)"

# key: (label, value $m, source)
ANNUAL: dict[str, tuple[str, float, str]] = {
    "fy25_rev": ("FY2025 total revenue", 20080, XBRL_10K + ", tag Revenues"),
    "fy25_nii": ("FY2025 net interest income", 4944, XBRL_10K + ", tag InterestIncomeExpenseNet"),
    "fy25_exp": ("FY2025 noninterest expense", 13054, XBRL_10K + ", tag NoninterestExpense"),
    "nm25_rev": ("9M2025 total revenue", 14901, ER + ", nine-months column"),
    "q3_nii_10q": ("3Q26 net interest income", 1423, XBRL_10Q),
    "q3_exp_10q": ("3Q26 noninterest expense", 3489, XBRL_10Q),
    "q3_nic_10q": ("3Q26 net income applicable to common", 1608, XBRL_10Q),
    "q3_eps_10q": ("3Q26 diluted EPS", 2.34, XBRL_10Q),
}

# key: (label, unit, fmt, base, bull, bear, note, key_assumption)
INPUTS: list[tuple[str, str, str, str, float, float, float, str, bool]] = [
    (
        "auca_g",
        "AUC/A growth per quarter",
        "% q/q",
        "pct",
        0.015,
        0.025,
        -0.015,
        "Applied to consolidated and segment AUC/A. 3Q25-3Q26 averaged ~2.3% q/q (market-driven).",
        True,
    ),
    (
        "debt_g",
        "Debt serviced growth per quarter",
        "% q/q",
        "pct",
        0.008,
        0.012,
        0.003,
        "3Q25-3Q26 averaged ~1.5% q/q.",
        False,
    ),
    (
        "accts_g",
        "Clearing account growth per quarter",
        "% q/q",
        "pct",
        0.010,
        0.015,
        0.005,
        "3Q25-3Q26 averaged ~1.3% q/q.",
        False,
    ),
    (
        "payvol_g",
        "Payment volume growth per quarter",
        "% q/q",
        "pct",
        0.005,
        0.010,
        -0.005,
        "Volumes flat over the last three quarters.",
        False,
    ),
    (
        "collat_g",
        "Collateral balance growth per quarter",
        "% q/q",
        "pct",
        0.015,
        0.025,
        -0.010,
        "3Q25-3Q26 averaged ~3.3% q/q.",
        False,
    ),
    (
        "aum_g",
        "AUM growth per quarter",
        "% q/q",
        "pct",
        0.005,
        0.020,
        -0.025,
        "AUM roughly flat over five quarters.",
        True,
    ),
    (
        "aiea_g",
        "Interest-earning assets growth per quarter",
        "% q/q",
        "pct",
        0.005,
        0.010,
        -0.005,
        "Balance sheet flat for three quarters.",
        False,
    ),
    (
        "as_rate_chg",
        "Asset Servicing fee rate change vs 3Q26",
        "%",
        "pct",
        0.0,
        0.01,
        -0.03,
        "Applied once to the 3Q26 implied bp rate; Bear reflects repricing pressure.",
        True,
    ),
    (
        "other_rate_chg",
        "Other fee-rate drivers change vs latest",
        "%",
        "pct",
        0.0,
        0.01,
        -0.02,
        "Issuer Services, Pershing, Payments, Clearance & Collateral, IM fee rates.",
        False,
    ),
    (
        "fx_adj",
        "FX revenue vs trailing-4Q average",
        "%",
        "pct",
        0.0,
        0.10,
        -0.15,
        "FX is volatility-driven; run-rate with a scenario shift.",
        False,
    ),
    (
        "nim",
        "Net interest margin",
        "%",
        "pct2",
        0.0146,
        0.0150,
        0.0136,
        "3Q26 1.43%, 2Q26 1.45%. Base calibrated so FY2026 NII grows ~15% (secondary-sourced "
        "guidance).",
        True,
    ),
    (
        "fte_g",
        "Headcount change per quarter",
        "% q/q",
        "pct",
        -0.003,
        -0.008,
        0.0,
        "FTEs fell 5.3% from 3Q25 to 3Q26.",
        False,
    ),
    (
        "wage_g",
        "Cost per FTE growth per quarter",
        "% q/q",
        "pct",
        0.010,
        0.008,
        0.015,
        "Merit, incentive and benefits inflation.",
        True,
    ),
    (
        "software_g",
        "Software & equipment growth per quarter",
        "% q/q",
        "pct",
        0.020,
        0.015,
        0.030,
        "3Q25-3Q26 averaged ~2.3% q/q.",
        False,
    ),
    (
        "prof_g",
        "Professional services growth per quarter",
        "% q/q",
        "pct",
        0.010,
        0.0,
        0.020,
        "Volatile line; 3Q25-3Q26 averaged ~4% q/q.",
        False,
    ),
    (
        "provision",
        "Provision for credit losses per quarter",
        "$m",
        "m",
        10,
        0,
        60,
        "Last five quarters ranged from a $26m release to a $1m charge (derived).",
        False,
    ),
    (
        "tax_rate",
        "Effective tax rate",
        "%",
        "pct",
        0.228,
        0.225,
        0.235,
        "3Q26 effective rate 22.8%.",
        False,
    ),
    (
        "share_g",
        "Diluted share count change per quarter",
        "% q/q",
        "pct",
        -0.008,
        -0.010,
        -0.004,
        "Buybacks cut diluted shares ~0.9% per quarter over the last year.",
        False,
    ),
]

# key: (label, value, note). Secondary-sourced: not verified against BNY's own materials.
GUIDANCE: list[tuple[str, str, float, str]] = [
    (
        "g_rev_lo",
        "FY2026 revenue growth guidance, low",
        0.12,
        "Ex-notable items. Secondary source.",
    ),
    (
        "g_rev_hi",
        "FY2026 revenue growth guidance, high",
        0.13,
        "Ex-notable items. Secondary source.",
    ),
    ("g_nii", "FY2026 NII growth guidance (approx.)", 0.15, "Secondary source."),
    (
        "g_exp_lo",
        "FY2026 expense growth guidance, low",
        0.07,
        "Ex-notable items. Secondary source.",
    ),
    (
        "g_exp_hi",
        "FY2026 expense growth guidance, high",
        0.08,
        "Ex-notable items. Secondary source.",
    ),
]

# Peer comparison. Fees are quarterly $m, AUC/A is period-end $bn, 3Q26.
# key: (label, fee $m, AUC/A $bn, source, caveat)
PEERS: list[tuple[str, float, float, str, str]] = [
    (
        "BNY Asset Servicing / consolidated AUC/A",
        1264,
        63400,
        FS,
        "Your basis. Consolidated AUC/A includes Pershing, Wealth and Issuer assets that Asset "
        "Servicing fees do not earn on, so this understates the rate.",
    ),
    (
        "BNY Asset Servicing / Securities Services AUC/A",
        1264,
        45900,
        FS,
        "Closer match. Segment AUC/A is 'primarily Asset Servicing' and includes CIBC Mellon "
        "($2.3tn), whose fees are not consolidated.",
    ),
    (
        "State Street servicing fees / total AUC/A",
        1492,
        59173,
        "STT 8-K acc. 0000093751-26-000592",
        "Servicing fees cover custody, accounting, admin "
        "and middle office. AUC/A includes some assets serviced under joint ventures.",
    ),
    (
        "Northern Trust Asset Servicing trust fees / AS AUC/A",
        761.5,
        18533.7,
        "NTRS 8-K acc. 0000073124-26-000063",
        "Includes investment management, securities "
        "lending and other fees earned inside Asset Servicing, so not like-for-like.",
    ),
    (
        "Northern Trust custody & fund admin only / AS AUC/A",
        511.7,
        18533.7,
        "NTRS 8-K acc. 0000073124-26-000063",
        "Closest NTRS match to a pure custody rate.",
    ),
]

SOURCES: list[tuple[str, str, str]] = [
    (
        "BNY 3Q26 earnings release (8-K Ex 99.1), filed 2026-10-15",
        "https://www.sec.gov/Archives/edgar/data/1390777/000139077726000104/",
        "Quarterly P&L, expense lines, AUC/A, AUM, NIM, FTEs",
    ),
    (
        "BNY 3Q26 financial supplement (8-K Ex 99.2), same filing",
        "https://www.sec.gov/Archives/edgar/data/1390777/000139077726000104/",
        "Segment fee lines, volume drivers, NCI, preferred dividends, share count",
    ),
    (
        "BNY 10-Q for 3Q26 (XBRL), filed 2026-10-30",
        "https://www.sec.gov/Archives/edgar/data/1390777/000139077726000120/",
        "Cross-check of 3Q26 NII, expense, net income to common and EPS",
    ),
    (
        "BNY 10-K for FY2025 (XBRL), filed 2026-02-25",
        "https://www.sec.gov/Archives/edgar/data/1390777/000139077726000033/",
        "FY2025 revenue, NII and expense",
    ),
    (
        "SEC XBRL company facts API for BNY (CIK 1390777)",
        "https://data.sec.gov/api/xbrl/companyfacts/CIK0001390777.json",
        "Machine-readable values used for the tie-outs",
    ),
    (
        "State Street 3Q26 earnings release (8-K), filed 2026-10-14",
        "https://www.sec.gov/Archives/edgar/data/93751/000009375126000592/a3q26earningspressrelease.htm",
        "Peer servicing fees and AUC/A",
    ),
    (
        "Northern Trust 3Q26 earnings release (8-K Ex 99.1), filed 2026-10-21",
        "https://www.sec.gov/Archives/edgar/data/73124/000007312426000063/q32026earningsreleaseex991.htm",
        "Peer Asset Servicing fees and AUC/A",
    ),
    (
        "FY2026 guidance, secondary: Hudson Labs",
        "https://www.hudson-labs.com/research/bny-q3-2026-earnings-revenue-preview-guidance-key-metrics",
        "Guidance figures (NOT verified against BNY's own materials)",
    ),
    (
        "FY2026 guidance, secondary: Earnings Whispers",
        "https://www.earningswhispers.com/article/BNY/r110",
        "Guidance figures (NOT verified against BNY's own materials)",
    ),
    (
        "FY2026 guidance, secondary: Quartr event page",
        "https://quartr.com/events/the-bank-of-new-york-mellon-corporation-bny-q3-2026_3Y8nFxGs",
        "Earnings call reference",
    ),
]
