# Round 56 results

| Idea | Lookback | Held | Months | Over cash a year | Before costs | Sharpe | Newey-West t | Years up | Gold held | Qualifies? |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| 120. Dual momentum among ETFs and gold | 6 months | 1 | 105 | 10.0% | 10.7% | 0.58 | 1.90 | 6 of 9 | 26% | no |
| 120. Dual momentum among ETFs and gold | 6 months | 2 | 105 | 6.5% | 6.9% | 0.49 | 1.47 | 5 of 9 | 14% | no |
| 120. Dual momentum among ETFs and gold | 12 months | 1 | 99 | 3.1% | 3.6% | 0.20 | 0.61 | 4 of 9 | 26% | no |
| 120. Dual momentum among ETFs and gold | 12 months | 2 | 99 | 2.7% | 3.0% | 0.23 | 0.60 | 3 of 9 | 15% | no |

Fit years only (months to December 2016). At each month end the rule holds the top 1 or 2 of Nifty BeES, Junior BeES, Bank BeES and Gold BeES by their past return, each only if it beat 6.5% a year over the same months, from the next day's close; returns are over that cash rate, net of ETF trading costs. Yahoo's history of these ETFs starts in January 2009, so the first months the code counted (from April or October 2008) held nothing and count as zero. Gold held is the share of days in Gold BeES. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 56 ran nothing from 2017; the bar there would have been p below 0.05 / 120 = 0.000417.
