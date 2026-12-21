# Round 156 results

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 246. Liquidity hold-up | 10 | 25.4% | 29.3% | 2.49 | 4 of 5 | yes |
| 246. Liquidity hold-up | 20 | 15.8% | 19.7% | 2.11 | 3 of 5 | yes |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **−5.0%** | **−0.27** | **0.7723** | **2 of 6** |
| Twice the costs | −8.8% | −0.49 | 0.9070 | 2 of 6 |
| 2021 to 2023 | −5.8% | −0.33 | 0.7795 | 1 of 3 |
| 2024 on | −4.1% | −0.22 | 0.6444 | 1 of 3 |
| Long side | −0.0% | −0.00 | 0.5048 | 2 of 6 |
| Short side | −6.5% | −0.37 | 0.8576 | 3 of 6 |

The bar is p below 0.05 / 246 = 0.000203 by both Newey-West and a block bootstrap (p 0.7704), with a positive mean at 1.5 times the costs; the rule fails.
