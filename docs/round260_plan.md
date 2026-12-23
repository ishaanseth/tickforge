# Round 260 plan: Donchian breakouts and Bollinger Band reversals on every stock future

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md) and
[`NEW_SEARCH.md`](NEW_SEARCH.md). It uses round 257's split-adjusted share prices, round 252's futures returns and
universe and round 5's Nifty data, and downloads nothing.

## Where the ideas come from (METHOD rule 3)

Two more setups that retail courses teach for single stocks, each with its textbook settings, fixed now:

1. **Donchian 20-day breakout (the Turtle rule):** long a stock future after a close above the highest high of the
   previous 20 days, short after a close below the lowest low of the previous 20 days; a long is closed after a close
   below the lowest low of the previous 10 days and a short after a close above the highest high of the previous 10
   (Faith, "Way of the Turtle", 2007).
2. **Bollinger Band reversal (20, 2):** long after a close below the lower band (20-day average less two standard
   deviations of closes), short after a close above the upper band; closed after a close back across the 20-day
   average.

Round 257's Supertrend and RSI(2) on the same futures did not qualify on the fit years; these two rules are fixed by
their textbooks, not tuned after that. They are **ideas 357 and 358**, with real fits.

## The bar (METHOD rule 4)

356 tests so far; round 260 adds 2 ideas, so **358 tests**, and the bar is **0.05 / 358 = 0.000140**, with the 6-month
block bootstrap and the 1.5-times-costs check.

## Book and judging

Round 257's: positions read at the close of day t from prices up to day t, among shares with a future that day,
taken at the close of day t + 1; capital split equally among open positions; half of round 251's 0.131% futures round
trip on each opening and closing; judged beyond the market with the fit-month beta, frozen.

**Grid:** none. 2 settings, 2 ideas.

## Data check (before any fit)

Round 257's: at least 90% of fit-year days have at least 80 shares with a future and enough prices.

## Fit and test

- Fit on July 2016 to December 2020. An idea qualifies with a Newey-West t of at least 2 beyond the market and more
  than half the calendar years up, and is frozen with its beta.
- Before costs on the fit years: a description only.
- Each frozen idea runs once on January 2021 to November 2026 and passes only on rule 4.
