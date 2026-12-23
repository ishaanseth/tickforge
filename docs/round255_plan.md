# Round 255 plan: four retail breakout setups on the Nifty and Bank Nifty, traded within the session

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md) and
[`NEW_SEARCH.md`](NEW_SEARCH.md). It reads round 5's Yahoo files of the Nifty and Bank Nifty indexes' daily open, high,
low and close (`data/india/nifty.json`, `data/india/bank.json`, September 2007 to December 2026) and downloads nothing.

## Where the ideas come from (METHOD rule 3)

At his request, this round tests setups that Indian trading influencers teach on YouTube, Instagram, X and Reddit.
Four are among the most common, and none was tried by an earlier round (round 5's idea 31, "opening gaps", traded
the open's gap; these trade levels set the evening before):

1. **Previous day's high and low breakout:** buy if the index trades above yesterday's high, sell short if below
   yesterday's low, and close at the end of the day.
2. **Central pivot range (CPR) breakout:** from yesterday's high H, low L and close C, the pivot P = (H + L + C) / 3,
   BC = (H + L) / 2 and TC = 2P − BC; buy above the upper of TC and BC, sell below the lower, close at the end of the day.
3. **Narrow CPR, then the day's breakout:** setup 1, taken only on days whose CPR width (|TC − BC| / P) is below the
   20th percentile of its last 60 days. Influencers teach that a narrow CPR comes before a trending day.
4. **NR7, then the day's breakout:** setup 1, taken only on days after an NR7 day (yesterday's high-to-low range the
   smallest of the last 7), after Toby Crabel's "Day Trading with Short Term Price Patterns" (1990).

Every level is known at the previous close. Nothing here was chosen from any test-year result. These are **ideas 345
to 348**, with real fits.

## The bar (METHOD rule 4)

344 tests so far; round 255 adds 4 ideas, so **348 tests**, and the bar is **0.05 / 348 = 0.000144**, with the 6-month
block bootstrap and the 1.5-times-costs check.

## Fills (daily bars only, so the rules are conservative)

- An entry is a stop order at the level, resting from the start of the session. It fills at the level only if the
  day opened on the near side of it and the day's range then reached it (open below the buy level and high at or
  above it; open above the sell level and low at or below it). If the day opened through the level, no trade is taken:
  no fill at an opening price is assumed.
- If both the buy and the sell level are reached the same day, the order of the two is unknown, so both trades are
  booked (each closed at the close), which costs the distance between the levels: the worst case.
- Exit at the day's close. Each trade's return is its move from the level to the close over the level, on the index,
  as a stand-in for its near-month future.
- Costs per round trip, today's index futures charges (STT 0.02% on the sale, stamp duty 0.002% on the buy, round 5's
  exchange, SEBI and brokerage fees with GST) and slippage of 0.02% each way for the Nifty and 0.03% for Bank Nifty,
  twice round 5's, as stop orders pay more than limit orders.
- A day's return is the sum of its trades; a month's is the sum of its days.

**Grid:** the index (Nifty, Bank Nifty), for each idea. 8 settings, 4 ideas.

## Data check (before any fit)

For each index, at least 95% of fit-year days have a high above the low and an open between them; an index that
fails is dropped.

## Fit and test

- Fit on January 2008 to December 2020. For each idea, an index qualifies with a Newey-West t of at least 2 and more
  than half the calendar years up; the better qualifying Sharpe ratio is frozen.
- Before costs on the fit years: a description only.
- Each idea with a frozen index runs once on January 2021 to November 2026 and passes only on rule 4.
