# Round 208 plan: timing the Nifty with implied correlation

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Driessen, Maenhout and Vilkov (2009, *The Price of Correlation Risk*) showed that index options are dear because they
pay off when stocks start to move together, and Buss, Schönleber and Vilkov (2019, *Expected Correlation and Future
Market Returns*) found that the correlation implied by index and stock options predicts the market: when implied
correlation is high, the market's later returns are higher. Round 91 timed the Nifty with the realised correlation of
its stocks and round 84 with the variance risk premium; the correlation that option prices imply has not been tested
here. The idea comes from those papers, not from any result of this project, so it may be tested on 2021 to 2026. It
is idea 298.

## The bar (METHOD rule 4)

297 tests so far; round 208 adds 1 idea, so **298 tests**, and the bar is **0.05 / 298 = 0.000168**, with the
bootstrap and 1.5-times-costs checks.

## The reading

On each trading day from May 2016, from NSE's F&O files:

- The Nifty's at-the-money implied volatility, from round 85's reader: the average of the call and put implied
  volatility at the strike nearest the future, on the first expiry at least 7 calendar days away.
- Each stock's at-the-money straddle implied volatility on the first expiry at least 7 calendar days away, from round
  107's reader.
- A stand-in for the index's weights, since point-in-time Nifty weights are not available: the 50 stocks with an
  implied volatility that day and the largest futures open interest by value (open interest times the future's close,
  summed over expiries), weighted by that value.

Implied correlation is rho = (s_I² − Σ w² s²) / ((Σ w s)² − Σ w² s²), with s_I the Nifty's implied volatility and s
each stock's. Everything is known at that day's close.

## The rule

Long the Nifty near future while rho is above its median over the previous 120 trading days, short while it is below
(at least 60 of those days must have a reading), read every H days and traded at the next close (METHOD rule 1), with
round 77's Nifty futures leg and costs. Results are beyond the market, using the beta from the fit. **Grid:** H = 5
or 20. 2 settings.

## Data check (before any fit)

At least 90% of fit days must have a reading of rho and of its median.

## Fit and test

- Fit on January 2017 to December 2020 (the first months after May 2016 go to the median's 120 days). A setting
  qualifies with a Newey-West t of at least 2, more than half the calendar years up and at most 10% of months skipped;
  the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
