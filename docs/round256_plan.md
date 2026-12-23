# Round 256 plan: four retail swing-trading indicators on the Nifty future

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md) and
[`NEW_SEARCH.md`](NEW_SEARCH.md). It uses round 5's Nifty data and book (`r5common.build("nifty")`, Yahoo's index
closes with round 5's futures costs and a 5% yearly carry on longs) and downloads nothing.

## Where the ideas come from (METHOD rule 3)

At his request, more setups that Indian trading influencers teach for swing trading the Nifty, each with its usual
settings, fixed now. Round 5 tried time-series momentum and a single moving average (ideas 25 and 26); none of these
four rules was run before.

1. **Supertrend (10, 3):** the trailing band of 3 times the 10-day average true range (Wilder's smoothing) around the
   mid of the day's range; long while the close is above the band, short while below.
2. **EMA 9/21 crossover:** long while the 9-day exponential moving average of closes is above the 21-day one, short
   while below.
3. **MACD (12, 26, 9):** long while the MACD line (12-day EMA less 26-day EMA) is above its 9-day EMA signal line,
   short while below.
4. **Connors RSI(2):** long from a close with a 2-day RSI below 10 above the 200-day average, until a close above
   the 5-day average; short from a close with RSI(2) above 90 below the 200-day average, until a close below the 5-day
   average; flat otherwise (Connors and Alvarez, "Short Term Trading Strategies That Work", 2008).

Nothing here was chosen from any test-year result. These are **ideas 349 to 352**, with real fits.

## The bar (METHOD rule 4)

348 tests so far; round 256 adds 4 ideas, so **352 tests**, and the bar is **0.05 / 352 = 0.000142**, with the 6-month
block bootstrap and the 1.5-times-costs check.

## Timing, book and judging

- Every indicator is read at the close of day t from closes, highs and lows up to day t. The position changes at the
  close of day t + 1 (rule 1) and is held from there.
- Round 5's close-to-close book: futures costs on each change, carry paid while long and earned while short.
- Each idea is judged beyond the market: its monthly return less beta times the Nifty future's monthly excess return
  (round 5's `market`), with beta estimated on the fit months and frozen.

**Grid:** none; each idea has one setting. 4 settings, 4 ideas.

## Data check (before any fit)

At least 95% of fit-year days have a close, high and low, as the indicators need.

## Fit and test

- Fit on January 2008 to December 2020. An idea qualifies with a Newey-West t of at least 2 beyond the market and
  more than half the calendar years up, and is frozen with its beta.
- Before costs on the fit years: a description only.
- Each frozen idea runs once on January 2021 to November 2026 and passes only on rule 4.
