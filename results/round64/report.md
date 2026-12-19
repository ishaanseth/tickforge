# Round 64 results

| Idea | Days | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|---:|:---:|
| 128. Realised less implied volatility | 21 | 10 | 15.5% | 19.4% | 2.14 | 4 of 5 | yes |
| 128. Realised less implied volatility | 21 | 20 | 6.7% | 10.5% | 1.30 | 3 of 5 | no |
| 128. Realised less implied volatility | 63 | 10 | −5.5% | −1.8% | −0.86 | 1 of 5 | no |
| 128. Realised less implied volatility | 63 | 20 | −6.1% | −2.3% | −1.37 | 1 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **−6.1%** | **−0.38** | **0.8576** | **2 of 6** |
| Twice the costs | −10.0% | −0.62 | 0.9585 | 2 of 6 |
| 2021 to 2023 | −5.3% | −0.32 | 0.7841 | 1 of 3 |
| 2024 on | −7.0% | −0.43 | 0.7780 | 1 of 3 |
| Long side | 0.7% | 0.05 | 0.4559 | 3 of 6 |
| Short side | −8.0% | −0.58 | 0.9590 | 1 of 6 |

The bar is p below 0.05 / 128 = 0.000391 by both Newey-West and a block bootstrap (p 0.8520), with a positive mean at 1.5 times the costs; the rule fails.
