# Round 85 plan: timing the Nifty with its option smile

Written and committed before these rules were run on any years, under [`METHOD.md`](METHOD.md), on NSE's daily F&O
files from 2010.

## Where the ideas come from (METHOD rule 3)

- **166. Put skew** (Kelly, Pastor and Veronesi 2016; Bollerslev and Todorov 2011): when out-of-the-money index puts
  are dear against at-the-money options, investors are paying for crash protection, and later index returns are
  higher, as pay for bearing that fear.
- **167. Inverted term structure:** when near-month implied volatility is above next-month's, the market is under
  stress now; the same fear-premium argument says later returns are higher.

Round 67 used stock put skew across stocks and round 32 stock term structure across stocks; no round has timed the
index with its own smile. Neither was chosen from a result of this project, so both are new (166 and 167).

## The bar (METHOD rule 4)

165 tests so far; round 85 adds 2 ideas, so **167 tests**, and the bar is **0.05 / 167 = 0.000299**, with the
bootstrap and 1.5-times-costs checks.

## Readings, from day t's F&O file

- Nifty monthly options and futures only (the last-Thursday or, later, last-Tuesday expiry). The "front" month is
  the nearest monthly expiry at least 7 calendar days away; the "back" month the next one. Each month's forward is its
  future's close. Only options that traded that day (contracts above zero) are used; implied volatility is Black-76
  on the close (round 10's `iv_one`).
- **166:** front-month put implied volatility at the listed strike nearest 95% of the forward, less the average of
  the call and put implied volatilities at the strike nearest the forward.
- **167:** front-month at-the-money implied volatility (that average) less back-month's.
- **The position:** long the Nifty near future when the reading is above its median of the previous 250 F&O days,
  short below, read every H days and held from the close of day t+1 (rule 1) until the next reading. Round 77's book,
  monthly returns beyond the buy-and-hold future with beta frozen at fit.
- **Grid:** H = 5 or 20 days for each idea.

## Data check (before any fit)

At least 90% of fit-year F&O days must have each reading.

## Fit and test

- Fit on months February 2011 (after 250 days of readings) to December 2020. A setting qualifies with a Newey-West
  t of at least 2, more than half the calendar years up and at most 10% of months skipped; the best fit Sharpe is
  frozen with its beta. Before costs on the fit years: a description only.
- Each frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
