# Round 134 plan: reversal among drifting shares

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Singha (2025, arXiv 2511.12490, "Discovery of a 13-Sharpe OOS Factor: Drift Regimes Unlock Hidden Cross-Sectional
Predictability") reports that short-term reversal (with value) works far better among S&P 500 shares in a "drift
regime", defined as more than 60% of up days over the trailing 63 trading days. The claimed Sharpe ratio is
implausibly high, so this round expects little, but the conditioning is simple to test without value data: among
drifting shares only, buy last month's losers and sell last month's winners. Rounds 49, 64 and 78 tested reversal on
all stock futures; none conditioned on a drift regime. This idea was not chosen from a test-year result of this
project, so it is idea 224, with a real fit.

## The bar (METHOD rule 4)

223 tests so far; round 134 adds 1 idea, so **224 tests**, and the bar is **0.05 / 224 = 0.000223**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 8's split-adjusted share returns matched to stock-futures symbols on round 8's calendar, as built for round 133
(`data/india/r133/`). A signal read at the close of expiry day t uses share returns up to and including day t and
trades at the close of day t + 1 (rule 1).

## The score (fixed now)

For each stock-futures stock at expiry day t, over the last 63 share-file days: the share of days with a return above
0, among days with a return; at least 55 such days are needed. Only shares with that share above 60% are scored, by
minus their compounded return over the last 21 share-file days (at least 18 days with a return). Higher is bought.

## The book (fixed now)

Round 10's monthly long-short stock-futures book through `futbook.run`: the n highest scores bought and the n lowest
sold in equal rupees from the next close to the next expiry, with round 10's costs, judged beyond the market with the
fit-year beta, frozen.

**Grid:** n = 5 or 10. 2 settings (drifting shares are few, so n is smaller than usual).

## Data check (before any fit)

The 54 fit periods must have at least 4n scored stocks (20 for n = 5) in at least 90% of periods, or the round stops;
n = 10 is fitted only if it meets the same test with 40.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
