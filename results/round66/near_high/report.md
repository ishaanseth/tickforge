# Round 66 results

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 132. Near the 52-week high | 10 | 19.8% | 23.3% | 2.16 | 7 of 11 | yes |
| 132. Near the 52-week high | 20 | 12.7% | 16.3% | 1.65 | 6 of 11 | no |

Fit years: monthly stock expiries February 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **12.7%** | **0.55** | **0.0605** | **5 of 6** |
| Twice the costs | 8.8% | 0.39 | 0.1398 | 5 of 6 |
| 2021 to 2023 | 11.4% | 0.48 | 0.1661 | 2 of 3 |
| 2024 on | 13.9% | 0.64 | 0.0968 | 3 of 3 |
| Long side | 7.2% | 0.55 | 0.0661 | 5 of 6 |
| Short side | 1.3% | 0.07 | 0.4063 | 3 of 6 |

The bar is p below 0.05 / 132 = 0.000379 by both Newey-West and a block bootstrap (p 0.0664), with a positive mean at 1.5 times the costs; the rule fails.
