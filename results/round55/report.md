# Round 55 results

| Idea | N a side | Periods | Return a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|---:|---:|:---:|
| 119. Weights learned from past months | 10 | 41 | 4.6% | 8.5% | 0.27 | 2 of 4 | −0.68 | no |
| 119. Weights learned from past months | 20 | 41 | 7.2% | 11.1% | 0.49 | 2 of 4 | −0.73 | no |

Fit years only (expiries to December 2020, from the first period with 12 earlier periods of slopes), round 10's machine. Each period, each stock's centred ranks on four signals (60-day betting against beta, lottery stocks, residual momentum and residual reversal) are weighted by the average of every earlier period's cross-sectional regression slopes; the book is long the N highest and short the N lowest. Returns are net of round 10's costs with no market adjustment; Beta is to the Nifty future. The learned weights at the end of 2020 were 0.39, 0.96, 0.77 and 0.48 percentage points a period from the bottom to the top rank, in that order. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of periods skipped. No setting qualified, so round 55 ran nothing from 2021; the bar there would have been p below 0.05 / 119 = 0.000420.
