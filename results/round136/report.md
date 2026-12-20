# Round 136 results

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 226. Call against put open-interest growth | 10 | 5.6% | 9.5% | 1.32 | 4 of 5 | no |
| 226. Call against put open-interest growth | 20 | 5.2% | 9.1% | 2.22 | 3 of 5 | yes |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **5.5%** | **0.62** | **0.0624** | **4 of 6** |
| Twice the costs | 1.6% | 0.18 | 0.3241 | 4 of 6 |
| 2021 to 2023 | −0.5% | −0.05 | 0.5383 | 1 of 3 |
| 2024 on | 11.7% | 1.94 | 0.0002 | 3 of 3 |
| Long side | 5.8% | 0.57 | 0.1213 | 4 of 6 |
| Short side | −0.9% | −0.09 | 0.5847 | 3 of 6 |

The bar is p below 0.05 / 226 = 0.000221 by both Newey-West and a block bootstrap (p 0.0436), with a positive mean at 1.5 times the costs; the rule fails.
