# Round 131 plan: the overnight tug of war

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Akbas, Boehmer, Jiang and Koch (2022, Journal of Financial Economics, "Overnight returns, daytime reversals, and
future stock returns") split each day's return into the overnight part (previous close to open) and the daytime part
(open to close). They count, in each month, the days on which a positive overnight return was followed by a negative
daytime return (a "negative daytime reversal"), divide that count by its own average over the prior twelve months, and
find that US shares with the highest such abnormal frequency beat those with the lowest by 0.92% the next month
(t 5.19), with the gain coming overnight. Lou, Polk and Skouras (2019) describe the same overnight-against-daytime
"tug of war". No round of this project has used opening prices of shares. This idea was not chosen from a test-year
result of this project, so it is idea 221, with a real fit.

## The bar (METHOD rule 4)

220 tests so far; round 131 adds 1 idea, so **221 tests**, and the bar is **0.05 / 221 = 0.000226**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- NSE's daily share files already in `data/nsecm/cm/` (2007 to 2026), EQ series: each share's open, close and
  previous close. Overnight return = open / previous close - 1; daytime return = close / open - 1. Shares are matched
  to stock futures by symbol.
- A signal read at the close of expiry day t uses share files up to and including day t and trades at the close of
  day t + 1 (rule 1). Because the signal comes from the share files, its 12-month look-back can start before the
  F&O files do (May 2016); the trades use round 10's stock futures only.

## The score (fixed now)

For each stock-futures stock at expiry day t:

- NR = the share of the last 20 share-file days (ending at day t) with an overnight return above 0 and a daytime
  return below 0, among days with a valid open, close and previous close; at least 15 such days are needed.
- Base = the average NR over the twelve 20-day blocks before that window (240 share-file days), each block with at
  least 15 valid days; at least 9 such blocks are needed and the base must be above 0.
- Score = NR / base. Higher is bought.

## The book (fixed now)

Round 10's monthly long-short stock-futures book through `futbook.run`: the n highest scores are bought and the n
lowest sold in equal rupees from the next close to the next expiry, with round 10's costs, judged beyond the market
with the fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Data check (before any fit)

The 54 fit periods must have at least 4n scored stocks in at least 90% of periods for n = 10, or the round stops.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
