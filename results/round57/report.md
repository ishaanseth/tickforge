# Round 57 results

| Idea | Days before | Threshold | Trades | Won | Return a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| 121. Toward max pain | 1 | 0.0% | 322 | 40% | −10.0% | −6.9% | −3.88 | 0 of 5 | no |
| 121. Toward max pain | 1 | 0.5% | 111 | 34% | −4.7% | −3.6% | −3.07 | 0 of 5 | no |
| 121. Toward max pain | 3 | 0.0% | 322 | 42% | −4.4% | −1.3% | −0.69 | 1 of 5 | no |
| 121. Toward max pain | 3 | 0.5% | 159 | 45% | 0.2% | 1.7% | 0.04 | 2 of 5 | no |

Fit years only (expiries June 2016 to December 2020), every Nifty and Bank Nifty option expiry. D trading days before each expiry, the rule finds the strike where option buyers' total payout would be smallest (max pain) from that day's open interest, and buys the near-month index future if max pain is above the index by more than the threshold, or sells it if below, until the expiry's close. Each index has half the capital; returns are net of index futures costs with no market adjustment. Won is the share of trades that made money after costs. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 57 ran nothing from 2021; the bar there would have been p below 0.05 / 121 = 0.000413.
