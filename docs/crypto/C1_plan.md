# Crypto round C1 plan: four trend filters on Bitcoin

Written and committed before any crypto data was looked at, under [`METHOD.md`](METHOD.md).

## Where the ideas come from

Trend following is what crypto influencers teach most, and Liu and Tsyvinski (2021, "Risks and returns of
cryptocurrency") found that Bitcoin's own past returns predict its next ones. Four textbook filters, each fixed now,
each long Bitcoin while it says so and in cash otherwise:

1. **20-day momentum:** long while the last 20 days' return is positive.
2. **50-day average:** long while the close is above its 50-day average.
3. **200-day average:** long while the close is above its 200-day average.
4. **Golden cross:** long while the 50-day average is above the 200-day average.

These are **crypto ideas 1 to 4**.

## The bar

4 crypto tests, so the bar is **0.05 / 4 = 0.0125**, with the 6-month block bootstrap and the 1.5-times-costs check.

## The book

- Signals at the close of day t from closes up to day t; the position changes at the close of day t + 1.
- A day's return is the position times Bitcoin's close-to-close return; each change pays 0.3% (fee and slippage).
  Cash earns nothing. A month's return compounds its days.
- After-tax figures (a description): each round trip's gain, from entry to exit with its costs, is taxed at 30% if
  positive; TDS of 1% of each sale's value is either recovered at the end of its calendar year or lost.

**Grid:** none. 4 settings, 4 ideas.

## Data check (before any fit)

Bitcoin has a close on at least 99% of the calendar days from January 2015 to December 2020.

## Fit and test

- Fit on January 2015 to December 2020. An idea qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up.
- Before costs on the fit years: a description only. Buy-and-hold is reported as a description too.
- Each qualifying idea runs once on January 2021 to November 2026 and passes only on rule 4.
