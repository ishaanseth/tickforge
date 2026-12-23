# Round 258 plan: riding new listings after a strong first day

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md) and
[`NEW_SEARCH.md`](NEW_SEARCH.md). It reads NSE's share files already in `data/nsecm/cm/` and round 5's Nifty data,
and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Indian trading influencers often tell followers to buy an IPO that lists strongly and closes near its high, on the
view that strong demand on day one carries on. No earlier round traded single new listings (round 206 used the count
of new listings as a market signal). The listing day's own open is NSE's special pre-open auction for IPOs, which
this round never trades: it buys at a later close. Nothing here was chosen from any test-year result. This is
**idea 355**, with a real fit.

## The bar (METHOD rule 4)

354 tests so far; round 258 adds 1 idea, so **355 tests**, and the bar is **0.05 / 355 = 0.000141**, with the 6-month
block bootstrap and the 1.5-times-costs check.

## Events (from each day's file only)

- A listing day is the first day a company ISIN (starting INE) appears in an EQ-series line, when that ISIN has not
  appeared in any series in any earlier file since 2 January 2013 (the first file with ISINs) and its symbol has not
  appeared either. Days from 2 January to 30 June 2013 only build the list of ISINs already seen.
- NSE's previous close on a listing-day line is the issue price. The listing is strong when the day's close is at
  least 10% above the issue price and in the top quarter of the day's range ((close − low) / (high − low) ≥ 0.75), and
  at least ₹10 crore traded that day.

## The book

- Buy each strong listing at the close of the next file day, and sell it H file days later at the close.
- Capital is split equally among the open positions each day; the book is flat when none is open. Each position is
  hedged with a short Nifty future of the same value; the book's daily return is the positions' mean return less the
  Nifty future's excess return (round 5's `market`).
- Costs: delivery charges (stamp duty 0.015% on the buy, STT 0.1% on the buy and on the sale, exchange 0.00297%, SEBI
  0.0001% and brokerage 0.01% each side with GST) and slippage of 0.1% each side, plus round 5's Nifty futures costs
  for the hedge.
- A month's return is the sum of its days.

**Grid:** H of 5 or 20 days. 2 settings, one idea.

## Data check (before any fit)

At least 40 strong listings in July 2013 to December 2020.

## Fit and test

- Fit on July 2013 to December 2020. A setting qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up; the best qualifying Sharpe ratio is frozen.
- Before costs on the fit years: a description only.
- The frozen setting runs once on January 2021 to November 2026 and passes only on rule 4.
