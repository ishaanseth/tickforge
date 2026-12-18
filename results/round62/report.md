# Round 62 results

| Part | Weight | Fit: return a year | Fit: Sharpe | Test: return a year | Test: Sharpe | Test: years up |
|---|---:|---:|---:|---:|---:|---:|
| A. Selling the dearest stock straddles (round 12) | 0.14 | 7.3% | 0.63 | 4.0% | 0.73 | 3 of 6 |
| B. Away from max pain, last day (round 59) | 0.46 | 2.8% | 0.78 | 4.6% | 1.16 | 5 of 6 |
| C. The month's winners, last day (round 61) | 0.30 | 4.1% | 0.74 | 6.4% | 1.50 | 6 of 6 |
| D. Switching among Indian ETFs and gold (round 56) | 0.10 | 5.7% | 0.34 | 13.1% | 0.73 | 4 of 6 |
| **The book** | 1.00 | **4.1%** | **1.21** | **5.9%** | **1.70** | **6 of 6** |

The book by calendar year, after costs:

| 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---:|---:|---:|---:|---:|---:|
| 10.5% | 3.6% | 5.6% | 1.4% | 7.2% | 7.4% |

| Check | Return a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The test, as frozen** | **5.9%** | **1.70** | **0.0003** | **6 of 6** |
| 2021 to 2023 only | 6.4% | 1.82 | 0.0022 | 3 of 3 |
| 2024 on only | 5.4% | 1.56 | 0.0211 | 3 of 3 |
| Costs 1.25 times | 4.8% | 1.39 | 0.0023 | 6 of 6 |
| Costs 1.5 times | 3.7% | 1.08 | 0.0130 | 5 of 6 |
| Costs twice | 1.6% | 0.45 | 0.1707 | 4 of 6 |
| B and C ranked a day earlier | 5.8% | 1.63 | 0.0006 | 6 of 6 |

Weights are each part's inverse volatility on the fit years (July 2016 to December 2020), frozen in `results/round62/frozen.json` before the test ran. The test is January 2021 to November 2026, 71 months, after each part's own costs. It passes with a positive mean, more than half its years up and a one-sided Newey-West p (6 lags) below 0.05 / 126 = 0.000397. The book's worst month lost 1.9% and its deepest fall was 3.4%. Returns are per rupee of notional; margin is not modelled. Every row but the first is a description run after the test; B and C's returns were 0.91 correlated on the test months (0.45 on the fit years).
