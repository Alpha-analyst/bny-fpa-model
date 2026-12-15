# BNY driver-based FP&A model

This is a driver-based revenue and expense model for BNY (The Bank of New York Mellon Corporation). It is built only from BNY's own SEC filings and forecasts 4Q26E to 4Q27E under Base, Bull and Bear scenarios. It includes an expense build and a custody fee-rate comparison with State Street and Northern Trust.

> Portfolio exercise. Not investment advice, and not affiliated with BNY, State Street or Northern Trust.

## Deliverables

| File | What it is |
|---|---|
| `model/bny_fpa_model.xlsx` | The model: 9 sheets and about 990 live formulas. |
| `memo/memo.md`, `memo/memo.pdf` | A two-page memo covering results, method, peers, verification and risks. |
| `scripts/build_model.py` | Generates the workbook (openpyxl) from `model_data.py` and `model_layout.py`. |
| `scripts/verify_model.py` | Recalculates every formula with the `formulas` engine and checks for errors and failed tie-outs. |
| `docs/revenue-driver-tree.svg` (`.html` interactive) | Revenue driver tree (Archify) |
| `tests/test_model.py` | 28 pytest tests: source-data integrity, formula plumbing, recalculated outputs and scenario ordering. |

## Workbook map

| Sheet | Contents |
|---|---|
| Cover | Scope, colour legend and verification status. |
| Inputs | Scenario selector (C4), Asset Servicing AUC/A basis switch (C5), 18 drivers with Base, Bull and Bear values plus a rationale, and FY2026 guidance. |
| Historicals | Five quarters (3Q25 to 3Q26) keyed from the SEC filings, each with its source, plus FY2025 values and 10-Q cross-check values. |
| Revenue | Volume × rate drivers for each fee line, plus NII = average interest-earning assets × NIM ÷ 4. |
| Expenses | Staff = FTEs × cost per FTE; sub-custodian costs as a % of Asset Servicing fees; distribution costs as a % of investment management fees; growth and run-rate lines. |
| P&L | Pre-tax income, tax, NCI, preferred dividends, net income to common, diluted EPS and ratios; FY2026E compared with FY2025A and guidance; revenue chart. |
| Peers | Derived custody and asset servicing fee rates in bp, with caveats. |
| Checks | 30 tie-outs to the SEC filings. Cell C6 must read `ALL PASS`. |
| Sources | Links to every filing used. |

Conventions follow the usual banking colour scheme:

- **Blue:** inputs.
- **Black:** formulas.
- **Green:** links to another sheet.
- **Yellow fill:** key assumptions.
- **Grey fill:** forecast columns.

## Method

![BNY revenue driver tree](docs/revenue-driver-tree.svg)

Only **Asset Servicing** uses fee = AUC/A × fee rate. On consolidated AUC/A that rate is 0.80bp, your basis. On Securities Services segment AUC/A it is 1.10bp, which is the better-matched denominator. The two series grow at the same scenario rate, so the basis switch changes which rate the model shows, not the forecast fee.

Each other fee line has its own driver:

| Fee line | Driver |
|---|---|
| Issuer Services | Debt serviced × trailing-4Q rate |
| Pershing | Clearing accounts × revenue per account |
| Payments & Trade | Daily payment volume × fee |
| Clearance & Collateral | Average collateral × bp |
| Investment management | AUM × bp |
| FX | Trailing-4Q run-rate, shifted by scenario |
| Small fee lines | Trailing-4Q run-rate |

## Running it

```bash
python -m venv .venv && .venv/bin/pip install openpyxl formulas reportlab markdown pytest pytest-cov
.venv/bin/python scripts/build_model.py                    # writes model/bny_fpa_model.xlsx
.venv/bin/python scripts/verify_model.py                   # formulas: 993  errors: 0  Checks: ALL PASS
.venv/bin/python scripts/verify_model.py model/bny_fpa_model.xlsx 3   # Bear scenario
.venv/bin/python -m pytest --cov                           # 28 passed, 99% coverage
.venv/bin/python scripts/md_to_pdf.py memo/memo.md memo/memo.pdf
```

openpyxl writes formulas without cached values, and the workbook is set to recalculate fully when opened. Excel and Numbers show values on open. Some file previewers, such as Quick Look, show empty cells.

## Sources

All historical figures come from public SEC filings. These are factual data, so no licence restricts their use.

| Figure | Source |
|---|---|
| Quarterly P&L, expense lines, AUC/A, AUM, NIM, FTEs | BNY 3Q26 earnings release, 8-K Ex 99.1, [acc. 0001390777-26-000104](https://www.sec.gov/Archives/edgar/data/1390777/000139077726000104/) |
| Segment fee lines, volume drivers, NCI, preferred dividends, share count | BNY 3Q26 financial supplement, 8-K Ex 99.2, same filing |
| Cross-checks | BNY 3Q26 10-Q XBRL, [acc. 0001390777-26-000120](https://www.sec.gov/Archives/edgar/data/1390777/000139077726000120/) |
| FY2025 revenue (20,080), NII and expense | BNY FY2025 10-K XBRL, [acc. 0001390777-26-000033](https://www.sec.gov/Archives/edgar/data/1390777/000139077726000033/) |
| Peers | [State Street 3Q26 release](https://www.sec.gov/Archives/edgar/data/93751/000009375126000592/a3q26earningspressrelease.htm); [Northern Trust 3Q26 release](https://www.sec.gov/Archives/edgar/data/73124/000007312426000063/q32026earningsreleaseex991.htm) |

## Verification status

- **Verified:** each Q3 2026 figure you supplied matches BNY's filings: revenue $5,676m, fee revenue $4,078m, NII $1,423m, NIM 1.43%, AUC/A $63.4tn, AUM $2.2tn ($2,187bn). FY2025 revenue of $20,080m ties to the 10-K XBRL.
- **Derived:** all bp fee rates, including the peer rates, and the historical provision for credit losses (revenue − expense − pre-tax income).
- **Unverified:** the FY2026 guidance figures. They come from secondary write-ups ([Hudson Labs](https://www.hudson-labs.com/research/bny-q3-2026-earnings-revenue-preview-guidance-key-metrics), [Earnings Whispers](https://www.earningswhispers.com/article/BNY/r110)) and were not checked against BNY's call transcript or slides. Guidance excludes notable items, while the model is on a reported basis.
- **Not tested:** the workbook has not yet been opened and recalculated in Excel or LibreOffice. The Python `formulas` engine was used instead.
- **Not yet available:** 4Q26 actuals, which BNY reports in January 2027.
