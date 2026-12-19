# Round 94 plan: timing the Nifty with the world's news about India

Written and committed before these rules were run on any years, and before the data was downloaded, under
[`METHOD.md`](METHOD.md).

## Where the ideas come from (METHOD rule 3)

Tetlock (2007, *Giving content to investor sentiment*) found that pessimistic news predicts lower market returns over
the next days, and later work found geopolitical risk weighs on emerging markets. The GDELT Project codes millions of
news reports a day into events, with who did what to whom and how negative the coverage was. No round has used news.
Neither idea was chosen from a result of this project, so both are new (178 and 179), with a real fit.

- **178. News tone:** the average tone of the day's reported events with an Indian actor, weighted by the number of
  articles. Long the Nifty near future when it is above its median of the previous 250 F&O days, short below.
- **179. Conflict:** the share of those articles about events GDELT codes as material conflict. Short the Nifty near
  future when it is above its 250-day median, long below.

## The bar (METHOD rule 4)

177 tests so far; round 94 adds 2 ideas, so **179 tests**, and the bar is **0.05 / 179 = 0.000279**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- GDELT 1.0's daily event files (`data.gdeltproject.org/events/YYYYMMDD.export.CSV.zip`), from April 2013, when the
  daily files begin. GDELT's terms allow any use with a citation to the GDELT Project
  (https://www.gdeltproject.org/), which the write-up gives. Only daily totals are kept, out of the repo.
- An event counts when its first or second actor's country code is IND. A day's file holds the events GDELT added
  that day, so its totals are known by that day's end. Because the file for day d appears after India's close on day
  d, the reading for F&O day t uses the file of the calendar day before t, and sets the position from the close of
  day t+1 (rule 1).
- **The book:** round 77's Nifty near future, rolled at expiry, with round 5's costs; monthly returns beyond its
  buy-and-hold future with beta frozen at fit.

## Grid (fixed now)

- For each idea: read every H F&O days and held until the next reading, H = 1 or 5. 4 settings in all.

## Data check (before any fit)

At least 90% of fit-year F&O days must have a reading.

## Fit and test

- Fit on months April 2014 (after 250 days of readings) to December 2020. A setting qualifies with a Newey-West t of
  at least 2, more than half the calendar years up and at most 10% of months skipped; each idea freezes its best
  qualifying setting by fit Sharpe, with its beta. Before costs on the fit years: a description only.
- Each frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
