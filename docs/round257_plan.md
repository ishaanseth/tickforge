# Round 257 plan: Connors RSI(2) and Supertrend on every stock future

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md) and
[`NEW_SEARCH.md`](NEW_SEARCH.md). It uses round 250's share panel and round 252's futures returns and universe (NSE's
share and F&O files already on disk) and round 5's Nifty data, and downloads nothing.

## Where the ideas come from (METHOD rule 3)

Two of the setups influencers teach most for single stocks, run on every stock future at once so that breadth works
for them. Round 256 ran them on the Nifty alone (its fit, which did not qualify, is the only result seen, and no
setting here was changed after it).

1. **Connors RSI(2) on each stock:** long a stock's future from a close with RSI(2) below 10 and above its 200-day
   average, until a close above its 5-day average; short from RSI(2) above 90 below the 200-day average, until a close
   below the 5-day average.
2. **Supertrend (10, 3) on each stock:** long each stock future while its close is above its Supertrend band, short
   while below.

These are **ideas 353 and 354**, with real fits.

## The bar (METHOD rule 4)

352 tests so far; round 257 adds 2 ideas, so **354 tests**, and the bar is **0.05 / 354 = 0.000141**, with the 6-month
block bootstrap and the 1.5-times-costs check.

## Prices, timing and book

- Indicators use split-adjusted share prices: closes chained from round 251's split-adjusted daily returns, with
  each day's high and low scaled by the same factor as its close.
- A position is chosen at the close of day t from prices up to day t, among shares with a stock future that day
  (round 252's universe), and taken at the close of day t + 1 (rule 1); it earns round 252's daily futures returns.
- Capital is split equally among the open positions each day (the book is flat when none is open). Each opened or
  closed position pays half of round 251's 0.131% round trip.
- Judged beyond the market: monthly return less beta times the Nifty future's monthly excess return (round 5's
  `market`), with beta estimated on the fit months and frozen.

**Grid:** none. 2 settings, 2 ideas.

## Data check (before any fit)

At least 90% of fit-year days have at least 80 shares with a future and the 200 days of prices the indicators need.

## Fit and test

- Fit on July 2016 to December 2020. An idea qualifies with a Newey-West t of at least 2 beyond the market and more
  than half the calendar years up, and is frozen with its beta.
- Before costs on the fit years: a description only.
- Each frozen idea runs once on January 2021 to November 2026 and passes only on rule 4.
