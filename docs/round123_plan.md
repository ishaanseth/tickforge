# Round 123 plan: selling straddles where option buyers have kept losing

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 12's
option cache and round 10's cache, and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Heston, Jones, Khorram, Li and Mo (2023, "Option Momentum", Journal of Finance) found that a US stock's delta-hedged
straddle return over the past 2 to 12 months predicts its straddle return next month: options whose buyers did badly
keep doing badly. Round 12 found that selling hedged straddles on Indian stocks earned about 13% a year of notional
before costs on 2016 to 2020 and about 3% after, and that a long-short straddle book loses to costs because buying
straddles pays the same slippage as selling them. This round therefore uses only the short side of option momentum:
it sells the straddles whose buyers lost most over the past year. No round has ranked straddles by their own past
returns. The idea was not chosen from a test-year result (round 12 tested nothing on 2021 to 2026), so it is idea 213,
with a real fit.

## The bar (METHOD rule 4)

212 tests so far; round 123 adds 1 idea, so **213 tests**, and the bar is **0.05 / 213 = 0.000235**, with the
bootstrap and 1.5-times-costs checks.

## The rule (fixed now)

- **Past straddle return:** for a stock and a past period, round 12's at-the-money straddle bought at the close after
  the expiry and hedged daily with the stock future to the close before the next expiry, before any costs, per rupee
  of the future at entry. All of a past period's prices are known before the next period's signal.
- **Score at period i:** the mean of the stock's past straddle returns over periods i−12 to i−2 (the most recent
  period skipped, as in the paper), with at least 8 of the 11 available.
- **The book:** round 12's short hedged straddles, with round 12's costs and universe (the 100 stocks with the most
  option open interest on the signal day), sold on the K stocks with the lowest scores. A period with fewer than K / 2
  straddles that can be traded is flat (round 12's rule). Judged beyond the market with the fit-year beta, frozen.
- **Grid:** K = 10 or 20. 2 settings.

## Data check (before any fit)

In at least 90% of fit periods, at least 2K universe stocks must have a score; otherwise that K is dropped.

## Fit and test

- Fit on expiries July 2017 to December 2020 (a score needs a year of past periods, and round 12's periods start in
  July 2016). A setting qualifies with a Newey-West t of at least 2, more than half the calendar years up and at most
  10% of periods skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
