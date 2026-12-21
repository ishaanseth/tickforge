# Round 185 plan: shares that close locked at their upper price limit

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Most NSE shares outside the F&O segment trade inside a daily price band of 2%, 5%, 10% or 20%. A share that closes
at the top of its band with the close equal to the day's high has buyers left unfilled at the limit, and the price
it would have reached is only found on later days. Studies of daily price limits (Kim and Rhee 1997 on Tokyo; Chen,
Kim and Rhee 2005 on China; Wong, Chang and Tu 2009 on Taiwan) find that prices keep moving the same way after a
limit hit, the "delayed price discovery" effect. No round has used price-limit hits; rounds 18, 161 and 162 used
heavy trading and big moves among the most traded shares, which rarely have bands. This idea was not chosen from a
test-year result of this project, so it is idea 275, with a real fit.

## The bar (METHOD rule 4)

274 tests so far; round 185 adds 1 idea, so **275 tests**, and the bar is **0.05 / 275 = 0.000182**, with the
bootstrap and 1.5-times-costs checks.

## Data

NSE's daily share files already in `data/nsecm/cm/` (both file formats), EQ series, keyed by ISIN: open, high, low,
close, previous close and rupees traded. Round 5's Nifty data for the hedge and the market.

## The event (fixed now)

On day t a share has a **locked upper close** when its close equals its high, its return over the file's previous
close is within 0.25 percentage points of 2%, 5%, 10% or 20% and at least 1.9%, and the median rupees it traded over
the previous 60 file days is at least Rs 50 lakh (with at least 40 of those days traded).

## The trade

- Bought at the first close from day t + 1 on (rule 1), within 5 file days, at which the share is not again locked
  at its upper limit (a locked close cannot be bought); dropped if there is none.
- Hedged with a Nifty futures short of the same value; held for H file days after the purchase, then sold at the
  first close that is not locked at the lower limit (close equal to the low and a fall within 0.25 points of a
  band).
- The book holds every open position in equal weights each day; a day with no position earns zero. Each purchase and
  sale pays round 8's share costs and round 5's Nifty futures costs, divided by the number of positions open that day.
- Monthly sums of the daily returns, beyond the market with the fit-year beta, frozen.

**Grid:** H = 5 or 20 file days. 2 settings.

## Data check (before any fit)

At least 90% of fit months must have 10 or more purchases, or the round stops.

## Fit and test

- Fit on January 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
