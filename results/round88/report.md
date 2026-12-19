# Round 88 results

| Idea | Model | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|---:|:---:|
| 172. Learned combination | ridge regression | 10 | 12.5% | 16.3% | 1.11 | 3 of 7 | no |
| 172. Learned combination | ridge regression | 20 | 7.5% | 11.3% | 0.76 | 3 of 7 | no |
| 172. Learned combination | boosted trees | 10 | 15.6% | 19.4% | 1.34 | 3 of 7 | no |
| 172. Learned combination | boosted trees | 20 | 12.7% | 16.5% | 1.29 | 3 of 7 | no |

Fit years: monthly stock expiries February 2014 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000291.
