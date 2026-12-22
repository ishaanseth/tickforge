# Round 253 plan: a monthly book of stock futures picked by a model trained on twelve years of shares

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md) and
[`NEW_SEARCH.md`](NEW_SEARCH.md). It reads round 250's table of measures and round 252's futures returns (NSE's
share and F&O files already on disk) and round 8's Nifty returns, and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Gu, Kelly and Xiu (2020) predicted monthly returns, and found that models trained on many years of many shares
beat any single measure. Round 88 combined 28 stock-futures scores with a model fitted on only the previous 36
monthly periods. This round trains round 250's model on every share in round 250's universe from October 2008, far
more data than round 88 had, predicts a month ahead, and trades stock futures, judged on the futures' own closes as
round 252 was. Round 252's weekly book did not qualify on its fit years (it made 18% a year, t 1.36, with a beta of
−0.51); a month amortises the futures' costs over four times as long, and this round is judged beyond the market with
its fit beta so that a lean against the market cannot carry it. Neither choice was taken from any test-year result.

So this is **idea 343**, with a real fit.

## The bar (METHOD rule 4)

342 tests so far; round 253 adds 1 idea, so **343 tests**, and the bar is **0.05 / 343 = 0.000146**, with the
6-month block bootstrap and the 1.5-times-costs check.

## Signal days, target and model

- Signal days: the last share-file day of each calendar month.
- Measures: round 250's 24 ranked measures for round 250's universe at the signal day's close.
- Target for training: the share's summed daily log return (round 251's split-adjusted moves) from the close of the
  day after the signal day to the close of the day after the next signal day, clipped to ±50%, minus that day's
  universe mean.
- Model: round 250's, unchanged, retrained each January on every signal day from October 2008 whose target window
  ended before that January.

## The book

- On each signal day t, rank the universe's shares that have a stock future (round 252's universe, carried over days
  with no F&O file). From the close of day t + 1 to the close of the day after the next signal day, hold the N highest
  long and the N lowest short in their stock futures, equal rupees; a future kept on the same side pays no cost.
- Daily returns: round 252's (the futures' own closes; days with no F&O file, or after one, from the shares).
- Costs: round 251's 0.131% for a futures round trip, charged half on opening and half on closing a position.
- Beyond the market: each month's return minus beta times the Nifty's return that month (round 8's Nifty series),
  less 0.051% times |beta| for the month's Nifty futures hedge (today's index futures charges with round 5's 0.01%
  slippage a side). Beta is estimated on the fit months and frozen.

**Grid:** N of 10 or 20. 2 settings, one idea.

## Data check (before any fit)

At least 90% of the fit-year signal days have at least 4N shares with a future in the universe.

## Fit and test

- Fit on signal months from July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2 beyond
  the market and more than half the calendar years up; the best qualifying Sharpe ratio is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen setting runs once on January 2021 to November 2026, beyond the market with the frozen beta, and passes
  only on rule 4.
