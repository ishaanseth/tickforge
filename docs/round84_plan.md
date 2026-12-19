# Round 84 plan: timing the Nifty with the variance risk premium

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md), on round 5's India VIX
and Nifty series and round 77's futures.

## Where the idea comes from (METHOD rule 3)

Bollerslev, Tauchen and Zhou (2009, *Expected stock returns and variance risk premia*) found that the gap between
implied and realised variance predicts US market returns over the following months: when investors pay a lot for
protection, later returns are high. Round 5 timed the Nifty on the level of India VIX alone (idea 32, not qualified);
no round has used the gap. It was not chosen from a result of this project, so it is a new idea (165) with a real fit.

## The bar (METHOD rule 4)

164 tests so far; round 84 adds 1 idea, so **165 tests**, and the bar is **0.05 / 165 = 0.000303**, with the
bootstrap and 1.5-times-costs checks.

## The rule

- **The reading on day t:** VRP = (India VIX / 100)² − 252 × the mean squared daily log return of the Nifty index
  over the last 20 trading days (round 5's series, both known at day t's close).
- **The position:** long the Nifty near future when VRP is above its median of the previous 250 trading days, short
  when below; read every H days and held from the close of day t+1 (rule 1) until the next reading.
- **The book:** round 77's Nifty near future, rolled at expiry, with round 5's costs and a round trip at each roll;
  monthly returns beyond its buy-and-hold future, with beta fitted on the fit years and frozen.
- **Grid:** H = 5 or 20 trading days. 2 settings.

## Data check (before any fit)

At least 90% of fit-year F&O days must have a VRP reading and its median.

## Fit and test

- Fit on months February 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than
  half the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
