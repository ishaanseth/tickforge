# Round 65 results

| Idea | Days | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|---:|:---:|
| 129. Low idiosyncratic volatility | 21 | 10 | 26.3% | 30.2% | 2.05 | 3 of 5 | yes |
| 129. Low idiosyncratic volatility | 21 | 20 | 19.0% | 22.9% | 2.04 | 3 of 5 | yes |
| 129. Low idiosyncratic volatility | 63 | 10 | 35.3% | 39.1% | 2.18 | 4 of 5 | yes |
| 129. Low idiosyncratic volatility | 63 | 20 | 18.5% | 22.2% | 1.55 | 3 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **−3.6%** | **−0.17** | **0.6703** | **2 of 6** |
| Twice the costs | −7.5% | −0.36 | 0.8185 | 2 of 6 |
| 2021 to 2023 | −5.6% | −0.24 | 0.7480 | 1 of 3 |
| 2024 on | −1.6% | −0.08 | 0.5455 | 1 of 3 |
| Long side | −0.1% | −0.01 | 0.5117 | 4 of 6 |
| Short side | −6.4% | −0.33 | 0.8299 | 2 of 6 |

The bar is p below 0.05 / 129 = 0.000388 by both Newey-West and a block bootstrap (p 0.6787), with a positive mean at 1.5 times the costs; the rule fails.
