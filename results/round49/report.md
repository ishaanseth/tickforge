# Round 49 results

| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 113. Residual reversal in stock futures | N = 10 | 1.1% | 5.0% | 0.11 | 3 of 5 | no |
| 113. Residual reversal in stock futures | N = 20 | 1.5% | 5.3% | 0.18 | 3 of 5 | no |

Fit years only (expiries July 2016 to December 2020), round 10's machine: on each monthly expiry day, buy the N stock futures whose share fell most against Nifty over the last 21 trading days, after taking out its beta and scaling by its own noise over the 231 trading days before, sell the N that rose most, until the next expiry, beyond the market. The data check found a median of 175 scored stocks a period, and at least 136. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 49 ran nothing from 2021; the bar there would have been p below 0.05 / 113 = 0.000442.
