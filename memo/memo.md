# BNY: driver-based revenue and expense outlook, 4Q26E to FY2027E

**To:** FP&A review  **Date:** 15 December 2026  **Model:** the Excel workbook in this repo's model folder

> Portfolio exercise built only from public SEC filings. Not investment advice and not affiliated with BNY. Forecasts are illustrative.

## Bottom line

- In the Base case, FY2026 revenue is **$22.5bn (+12.1%)** and FY2027 is **$23.3bn (+3.8%)**. Diluted EPS is **$9.42** in FY2026 and **$9.96** in FY2027.
- The Base case sits inside the FY2026 guidance range for revenue (+12–13%) and NII (about +15%). That guidance comes from secondary sources and has not been checked against BNY's own materials.
- Base expense growth is **6.0%**, below the +7–8% guidance. Part of the gap is the basis. Guidance excludes notable items, while the model compares reported FY2026E with reported FY2025, which includes notables.
- Asset Servicing is the only fee line driven by AUC/A × fee rate. On consolidated AUC/A the rate is **0.80bp**, matching your number. On Securities Services AUC/A it is **1.10bp**, and that is the better-matched denominator.

## Scenarios

| $m unless stated | FY25A | FY26E Base | FY26E Bull | FY26E Bear | FY27E Base | FY27E Bull | FY27E Bear |
|---|---|---|---|---|---|---|---|
| Total revenue | 20,080 | 22,500 | 22,641 | 22,189 | 23,347 | 24,368 | 21,174 |
| Net interest income | 4,944 | 5,693 | 5,741 | 5,580 | 5,891 | 6,159 | 5,299 |
| Noninterest expense | 13,054 | 13,837 | 13,822 | 13,849 | 14,365 | 14,126 | 14,609 |
| Pre-tax margin | n/a | 38.5% | 39.0% | 37.4% | 38.3% | 42.0% | 29.9% |
| Diluted EPS ($) | n/a | 9.42 | 9.63 | 8.98 | 9.96 | 11.59 | 6.77 |

FY2026E is the reported 1Q–3Q26 plus the modelled 4Q26E, so most of FY2026 is already actual. FY2027 is where the scenarios spread out.

- **Bull:** AUC/A +2.5% and AUM +2.0% per quarter, NIM 1.50%, a fee rate 1% higher.
- **Bear:** markets −1.5% to −2.5% per quarter, NIM 1.36%, Asset Servicing repricing of −3%, FX revenue −15%.

## How the revenue is built

| Fee line | 3Q26 actual ($m) | Driver | 3Q26 implied rate |
|---|---|---|---|
| Asset Servicing | 1,264 | AUC/A × fee rate | 0.80bp consolidated; 1.10bp segment |
| Issuer Services | 449 | Debt serviced × trailing-4Q rate | 1.01bp (seasonal: depositary receipt fees peak in 2Q/3Q) |
| Pershing (Wealth Solutions) | 554 | Clearing accounts × revenue per account | $251 a year |
| Payments & Trade | 232 | Daily USD payment volume × fee | $902 per daily payment per quarter |
| Clearance & Collateral | 464 | Average collateral × fee rate | 2.25bp |
| Investment management | 802 | AUM × fee rate | 14.7bp |
| FX, other, performance, distribution | various | Trailing-4Q run-rate (FX shifts by scenario) | n/a |

Net interest income is average interest-earning assets × NIM ÷ 4. The Base NIM of 1.46% is set so that FY2026 NII grows about 15%.

## How the expenses are built

- **Staff:** FTEs × cost per FTE. Cost per FTE was $38.7k a quarter in 3Q26, up from $35.5k in 3Q25 as headcount fell 5.3%.
- **Volume-linked costs:** sub-custodian and clearing costs run at 13.0% of Asset Servicing fees (trailing 4Q). Distribution expense runs at 9.5% of investment management fees.
- **Growth inputs:** software and professional services each have a quarterly growth input.
- **Everything else:** held at its trailing-4Q run-rate.

## Peer fee rates (derived, 3Q26 annualised)

| Measure | bp | Caveat |
|---|---|---|
| BNY Asset Servicing / consolidated AUC/A | 0.80 | The denominator includes assets the fee line doesn't earn on |
| BNY Asset Servicing / Securities Services AUC/A | 1.10 | Includes CIBC Mellon assets, whose fees aren't consolidated |
| State Street servicing fees / AUC/A | 1.01 | Servicing covers custody, accounting, administration and middle office |
| Northern Trust Asset Servicing trust fees / AS AUC/A | 1.64 | Includes investment management and securities lending fees |
| Northern Trust custody & fund administration only | 1.10 | Closest Northern Trust match to a pure custody rate |

Your peer figures hold: State Street is about 1.0bp and Northern Trust Asset Servicing about 1.6bp. Compared like for like, though, BNY's custody yield is close to both peers at about 1.1bp; it is not lower. The 0.8bp figure is mostly a denominator effect. None of these rates is company-reported. Each is quarterly fees × 4 ÷ period-end AUC/A.

## Verification

- **Ties to SEC filings:** every historical figure ties to BNY's 3Q26 8-K (Ex 99.1 and 99.2). The 3Q26 10-Q XBRL and FY2025 10-K XBRL were used as cross-checks. The workbook's Checks sheet runs 30 tie-outs, and all pass.
- **Recalculation:** the formulas were recalculated with the Python `formulas` engine. It found 993 formulas and no errors. It was also recalculated and saved in LibreOffice, with every check passing. It hasn't been opened in Microsoft Excel.
- **Unverified:** the FY2026 guidance figures (secondary sources).
- **Derived:** the fee rates, the peer rates and the historical provision for credit losses.
- **Not yet available:** 4Q26 actuals, due in January 2027.

## Key risks to the forecast

1. **Market levels.** These drive AUC/A and AUM. Each 1% change in AUC/A moves annual Asset Servicing fees by about $50m.
2. **NIM.** Each 5bp of NIM is about $200m of annual NII.
3. **Fee-rate pressure at contract renewals.** The Bear case applies −3% to the Asset Servicing fee rate.
4. **Seasonality.** Issuer Services and FX are seasonal, and the run-rate method smooths that out.
