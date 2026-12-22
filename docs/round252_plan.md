# Round 252 plan: round 251's weekly futures book, with days that have no F&O file filled from the shares

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md) and
[`NEW_SEARCH.md`](NEW_SEARCH.md). It reads the same files as round 251 and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Round 251's data check failed: 24 of its 222 fit-year signal days (10.8%) have no F&O file on disk, so no share had
a future on them. This round is round 251 with two changes, fixed now, before any fit:

1. **Universe on a day with no F&O file:** a share counts as having a future if it had a traded near-month future in
   the latest F&O file on or before the signal day (at most five trading days earlier).
2. **Returns on such days:** a held future earns the share's own daily return (round 251's split-adjusted move) on
   any day whose own F&O file or the previous trading day's is missing. Every other day is judged on the futures'
   own closes, as in round 251.

Nothing else changes: signal days, measures, target, model, book, costs and grid are round 251's. Round 251 ran no
fit, so no result of it shaped this one. It is **idea 342**, with a real fit.

## The bar (METHOD rule 4)

341 tests so far (round 251 counted); round 252 adds 1, so **342 tests**, and the bar is **0.05 / 342 = 0.000146**,
with the 6-month block bootstrap and the 1.5-times-costs check.

## Data check (before any fit)

As round 251's: at least 90% of the fit-year signal days have at least 4N shares with a future in the universe.

## Fit and test

As round 251's: fit on July 2016 to December 2020 (N of 10 or 20; a Newey-West t of at least 2 and more than half the
years up; the best qualifying Sharpe ratio frozen; beta to the Nifty reported), before costs as a description, and
one test on January 2021 to November 2026 under rule 4. The share of position-days filled from the shares is
reported for both.

## Amendment 1 (before the fit)

Round 251's plan put a futures round trip at about 0.127%. Its own parts (STT 0.02%, stamp duty 0.002%, fees with
GST about 0.0046% a side, slippage 0.05% a side) add up to 0.131%, which is what the code charges. Nothing else
changes.
