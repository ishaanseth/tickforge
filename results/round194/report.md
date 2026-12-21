# Round 194 results

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 284. Nominal price | 10 | 27.0% | 30.8% | 2.24 | 5 of 5 | yes |
| 284. Nominal price | 20 | 24.9% | 28.8% | 2.56 | 3 of 5 | yes |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **−6.9%** | **−0.40** | **0.8972** | **2 of 6** |
| Twice the costs | −10.8% | −0.62 | 0.9748 | 1 of 6 |
| 2021 to 2023 | −14.5% | −0.73 | 0.9890 | 0 of 3 |
| 2024 on | 0.8% | 0.06 | 0.4582 | 2 of 3 |
| Long side | −1.2% | −0.12 | 0.6179 | 3 of 6 |
| Short side | −7.9% | −0.48 | 0.9219 | 1 of 6 |

The bar is p below 0.05 / 284 = 0.000176 by both Newey-West and a block bootstrap (p 0.8847), with a positive mean at 1.5 times the costs; the rule fails.
