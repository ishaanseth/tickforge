# Round 29 results

| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Periods skipped | Qualifies? | Tested? |
|---|---|---:|---:|---:|---:|---:|:---:|:---:|
| 93. Rollover above its usual | Buy rolled over most, N = 10 | 10.1% | 13.8% | 3.07 | 4 of 5 | 2 of 54 | yes | yes |
| 93. Rollover above its usual | Buy rolled over most, N = 20 | −0.3% | 3.4% | −0.12 | 2 of 5 | 2 of 54 | no | no |
| 93. Rollover above its usual | Buy rolled over least, N = 10 | −17.5% | −13.8% | −5.14 | 1 of 5 | 2 of 54 | no | no |
| 93. Rollover above its usual | Buy rolled over least, N = 20 | −7.1% | −3.4% | −2.54 | 1 of 5 | 2 of 54 | no | no |

Fit years only (expiries July 2016 to December 2020), round 10's book: each stock future's rollover on expiry day (open interest in later contracts over all of it) less its mean on the 3 expiries before; buy the N highest and sell the N lowest, or the reverse, in equal rupees, net of round 10's costs. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of periods skipped; the qualifier with the highest Sharpe ratio was frozen and tested once.

The test of the frozen rule (buy rolled over most, N = 10, market beta 0.14 from the fit years):

| Expiries | Beyond the market a year | p (one-sided) | Years up |
|---|---:|---:|---:|
| **2021 to 2026 (the test)** | **−1.3%** | 0.59 | 2 of 6 |
| 2021 to 2023 | −4.0% | 0.69 | 1 of 3 |
| 2024 on | 1.5% | 0.43 | 1 of 3 |
| 2021 to 2026 at twice the costs | −5.1% | 0.82 | 2 of 6 |
| Bought side less the market | 0.8% | 0.42 | 4 of 6 |
| Sold side: the market less the futures sold | −1.6% | 0.62 | 2 of 6 |

Bar: p below 0.05 / 93 = 0.000538. Passes: no.
