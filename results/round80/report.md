# Round 80 results

| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 159. Following clients | median of 20 days, held 1 day | 6.9% | 10.2% | 1.95 | 6 of 9 | no |
| 159. Following clients | median of 20 days, held 5 days | 11.6% | 13.7% | 2.40 | 8 of 9 | yes |

Fit years: April 2012 to December 2020, the Nifty near future, beyond its buy-and-hold future with beta fitted on these years, readings from day t's participant file traded at day t+1's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Chosen from round 79's fit years, so this fit is only a formality.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Bootstrap p | Years up | Passes? |
|---|---:|---:|---:|---:|---:|:---:|
| 159. Following clients | −7.0% | −0.54 | 0.9184 | 0.9016 | 2 of 6 | no |

The bar is p below 0.05 / 159 = 0.000314 by both Newey-West and the bootstrap.
