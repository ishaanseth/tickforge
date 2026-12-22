# Round 251 plan: a weekly book of stock futures picked by a model trained on earlier years

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md) and
[`NEW_SEARCH.md`](NEW_SEARCH.md). It reads round 250's table of measures (`data/india/table250.npz`, from NSE's share
files already on disk) and NSE's daily F&O files already in `data/nsefo/` (May 2016 on), and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Round 250's book made its money at opening prices of shares that have no futures; where a future exists, the
future's own prices showed none of it. This round asks for an edge that is paid in futures prices from the start: it
trades stock futures at the close, holds them for a week, and is judged on the futures' own closes.

- Gu, Kelly and Xiu (2020) found that a model fed many ordinary price and volume measures predicts the cross-section of
  returns better than any one of them, and that short-horizon reversal and liquidity measures carry much of it.
- Lehmann (1990) and Lo and MacKinlay (1990) found weekly reversal in shares; it is strongest where individual
  traders are a large share of trading, as in India.
- No earlier round held stock futures for a week. Earlier rounds held them from one monthly expiry to the next, one
  signal at a time. Round 250's 24 measures are reused unchanged, and the model is retrained each January on earlier
  years only. Nothing here was chosen from a test-year result: round 250's checks after its test are what led to
  judging on futures prices, but none of this round's choices (measures, model, holding period, book) was picked from
  its test numbers.

So this is **idea 341**, with a real fit.

## The bar (METHOD rule 4)

340 tests so far; round 251 adds 1 idea, so **341 tests**, and the bar is **0.05 / 341 = 0.000147**, with the
6-month block bootstrap and the 1.5-times-costs check.

## Signal days, target and model

- Signal days: every fifth trading day in the share files, counted from the first file day (the 1st, 6th, 11th, ...).
- Measures: round 250's 24 ranked measures for round 250's universe (the 200 most traded EQ shares), at the signal
  day's close.
- Target for training: the share's summed daily return (split-adjusted, as in round 250) from the close of the day
  after the signal day to the close five trading days later, clipped to ±30%, minus that day's universe mean.
- Model: round 250's, unchanged (ridge with penalty 1.0 plus LightGBM with its fixed settings, the two standardised
  and averaged), retrained each January on every signal day from October 2008 whose target window ended before that
  January, and used for that calendar year.

## The book

- On each signal day t, rank the shares of the universe that have a near-month stock future traded that day. At the
  close of day t + 1, hold the N highest long and the N lowest short in their stock futures, in equal rupees, until the
  close of the next signal day's t + 1. A future already held on the same side is kept and pays no cost.
- Returns from the futures' own closes: each day a future earns its nearest contract's close over the previous close
  (on an expiry day the expiring contract, then the next month's). A day's move more than 5% from the share's own move
  is taken as a corporate-action adjustment and replaced by the share's move, as in round 10.
- Costs per rupee for each position opened or closed: today's charges on stock futures (STT 0.02% on the sale, stamp
  duty 0.002% on the buy, exchange, SEBI and brokerage fees with GST as in round 10) and round 10's slippage of 0.05%
  each way, about 0.127% for a round trip.
- Return per rupee of the long side, summed over each calendar month.

**Grid:** N of 10 or 20. 2 settings, one idea.

## Data check (before any fit)

At least 90% of the fit-year signal days have at least 4N shares with a future in the universe.

## Fit and test

- Fit on signal days from July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2 and more
  than half the calendar years up; the best qualifying Sharpe ratio is frozen. Its beta to the Nifty future is
  reported as a description.
- Before costs on the fit years: a description only.
- The frozen setting runs once on January 2021 to November 2026 and passes only on rule 4.
