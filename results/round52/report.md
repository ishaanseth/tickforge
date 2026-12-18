# Round 52 results

| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Skipped | Qualifies? |
|---|---|---:|---:|---:|---:|---:|:---:|
| 116. Momentum in stock futures | N = 10 | 13.7% | 16.7% | 0.77 | 2 of 5 | 11 of 54 | no |

Fit years only (expiries July 2016 to December 2020), round 10's machine: on each monthly expiry day, buy the N stock futures whose share rose most over the 231 trading days ending a month before, sell the N that rose least, until the next expiry, beyond the market. Round 10's share returns start in May 2016, so the first year of periods had too little history: the data check found 20% of periods with under 80 scored stocks, which dropped N = 20 as the plan said, and N = 10 skipped those periods. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of its periods skipped. No setting qualified, so round 52 ran nothing from 2021; the bar there would have been p below 0.05 / 116 = 0.000431.
