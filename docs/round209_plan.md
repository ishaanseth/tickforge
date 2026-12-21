# Round 209 plan: implied correlation, carried over days with no file

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 208 meant to time the Nifty with the correlation implied by index and stock options (Driessen, Maenhout and
Vilkov 2009; Buss, Schönleber and Vilkov 2019) but stopped at its data check: 95 days on round 77's Nifty calendar in
2017 to 2020 have no F&O file here, so 89.9% of fit days had a reading against the 90% needed. No return was computed.
This round runs the same rule with one change made before any return is seen: on a day with no F&O file, the reading
is the last one from the previous 5 trading days, which was known at that day's close. The change comes from round
208's data check, not from any result, so under rule 3 it may be tested on 2021 to 2026. It is idea 299.

## The bar (METHOD rule 4)

298 tests so far; round 209 adds 1 idea, so **299 tests**, and the bar is **0.05 / 299 = 0.000167**, with the
bootstrap and 1.5-times-costs checks.

## The rule

Round 208's rule unchanged: each day, rho = (s_I² − Σ w² s²) / ((Σ w s)² − Σ w² s²) from the Nifty's at-the-money
implied volatility and the 50 stocks with an implied volatility and the largest futures open interest by value,
weighted by that value. Days with no F&O file take the last reading of the previous 5 trading days (none if there is
none); a day with a file but no reading stays without one. Long the Nifty near future while rho is above its median
over the previous 120 trading days, short below (at least 60 readings needed), read every H days and traded at the
next close, with round 77's Nifty futures leg and costs, beyond the market with the fit beta. **Grid:** H = 5 or 20.
2 settings.

## Data check (before any fit)

At least 90% of fit days must have a reading of rho and of its median.

## Fit and test

- Fit on January 2017 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
