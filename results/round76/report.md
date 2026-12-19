# Round 76 results

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 150. Dear against cheap | 10 | 27.0% | 30.9% | 3.43 | 10 of 11 | yes |
| 150. Dear against cheap | 20 | 24.0% | 27.9% | 3.69 | 10 of 11 | yes |

Fit years: monthly stock expiries February 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **−6.2%** | **−0.35** | **0.8578** | **2 of 6** |
| Twice the costs | −10.1% | −0.57 | 0.9579 | 1 of 6 |
| 2021 to 2023 | −12.7% | −0.65 | 0.9681 | 1 of 3 |
| 2024 on | 0.4% | 0.03 | 0.4807 | 1 of 3 |
| Long side | −1.2% | −0.12 | 0.6179 | 3 of 6 |
| Short side | −7.9% | −0.48 | 0.9219 | 1 of 6 |

The bar is p below 0.05 / 150 = 0.000333 by both Newey-West and a block bootstrap (p 0.8429), with a positive mean at 1.5 times the costs; the rule fails.
