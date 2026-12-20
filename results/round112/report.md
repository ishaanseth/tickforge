# Round 112 results

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 199. Speculative call buying | 10 | 20.3% | 24.2% | 2.02 | 5 of 5 | yes |
| 199. Speculative call buying | 20 | 17.6% | 21.4% | 2.16 | 4 of 5 | yes |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **−3.0%** | **−0.23** | **0.7337** | **3 of 6** |
| Twice the costs | −6.8% | −0.52 | 0.9240 | 1 of 6 |
| 2021 to 2023 | −6.2% | −0.44 | 0.8046 | 1 of 3 |
| 2024 on | 0.4% | 0.03 | 0.4757 | 2 of 3 |
| Long side | −0.1% | −0.01 | 0.5087 | 4 of 6 |
| Short side | −4.8% | −0.36 | 0.8420 | 3 of 6 |

The bar is p below 0.05 / 199 = 0.000251 by both Newey-West and a block bootstrap (p 0.7175), with a positive mean at 1.5 times the costs; the rule fails.
