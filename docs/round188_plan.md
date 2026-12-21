# Round 188 plan: a learned map from last month's daily returns

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Many short-horizon anomalies (one-month reversal, lottery stocks, the largest and smallest daily returns, return
skewness and kurtosis) are functions of the same thing: the past month's daily returns. Cakici, Fieberg, Neszveda,
Bianchi and Zaremba (2026, "A Unified Framework for Anomalies Based on Daily Returns", SSRN 6005614) learn the mapping
from those returns to next month's return directly, without fixing weights, and report that the resulting factor is
robust across subsamples and subsumes most short-horizon and lottery anomalies. Rounds 15, 49, 78, 168 and 177 tried
single functions of past daily returns; rounds 55 and 88 learned weights over other signals. No round has learned
weights over the daily returns themselves. This idea was not chosen from a test-year result of this project, so it
is idea 278, with a real fit.

## The bar (METHOD rule 4)

277 tests so far; round 188 adds 1 idea, so **278 tests**, and the bar is **0.05 / 278 = 0.000180**, with the
bootstrap and 1.5-times-costs checks.

## Learning the map (point in time)

- **Training cross-sections:** at each month end t from 2008 on, round 8's universe for that month end (the 200 most
  traded eligible shares, from that day's files), shares with a finite return on each of the last 21 share-file days
  to t. Features: those 21 returns sorted from largest to smallest; target: the share's return from t to the next
  month end. Features and target are each clipped at their cross-sectional 1st and 99th percentiles. One ordinary
  least-squares regression per month end, with an intercept, gives 21 slopes.
- **Weights at a scoring date D:** the mean of the slopes of every training month whose target month ended on or
  before D, once there are at least 36 of them.

## The book

Round 10's long-short book in stock futures: at each monthly expiry, each future's share is scored as its last 21
daily returns up to that day (round 134's share returns), sorted from largest to smallest, times the weights; the N
highest bought and the N lowest sold. **Grid:** N = 10 or 20. 2 settings.

## Data check (before any fit)

Round 10's check: at most 10% of fit periods may have fewer than 4N scored futures.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of periods skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
