# Round 143 results

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 233. Option-quiet against option-active, all month | 10 | 16.3% | 20.2% | 2.68 | 3 of 5 | yes |
| 233. Option-quiet against option-active, all month | 20 | 11.7% | 15.6% | 2.42 | 4 of 5 | yes |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **−1.8%** | **−0.12** | **0.6116** | **2 of 6** |
| Twice the costs | −5.7% | −0.37 | 0.8133 | 2 of 6 |
| 2021 to 2023 | −11.6% | −0.71 | 0.9076 | 0 of 3 |
| 2024 on | 8.3% | 0.59 | 0.1627 | 2 of 3 |
| Long side | 3.0% | 0.26 | 0.2840 | 2 of 6 |
| Short side | −6.7% | −0.44 | 0.8752 | 3 of 6 |

The bar is p below 0.05 / 233 = 0.000215 by both Newey-West and a block bootstrap (p 0.6105), with a positive mean at 1.5 times the costs; the rule fails.
