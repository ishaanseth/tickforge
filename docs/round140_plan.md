# Round 140 plan: option-active stock futures in the expiry week

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Stivers and Sun (2013, Journal of Banking and Finance, "Returns and option activity over the option-expiration week
for S&P 100 stocks") found that shares with heavy option activity earn high returns in the week that ends at the
monthly option expiry, beyond shares with less option activity and beyond their own other weeks, and suggest that
option market makers unwind short-share hedges as expiry nears. Ni, Pearson and Poteshman (2005) showed that hedge
rebalancing moves share prices near expiry. Indian stock options expire monthly and their open interest is large
against the stock futures. No round has traded the expiry week of individual stocks by option activity. This idea was
not chosen from a test-year result of this project, so it is idea 230, with a real fit.

## The bar (METHOD rule 4)

229 tests so far; round 140 adds 1 idea, so **230 tests**, and the bar is **0.05 / 230 = 0.000217**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- Round 10's daily stock futures and its expiry calendar; round 136's stock option open interest (all expiries, calls
  and puts, from NSE's daily F&O files, May 2016 on).
- For each monthly expiry day E, the signal day is the F&O day 6 days before E; positions open at the next close
  (5 F&O days before E, rule 1) and close at E's close, in the futures expiring at E.

## The score (fixed now)

Option activity = the stock's total option open interest on the signal day (all expiries, calls plus puts, in shares)
over its total stock-futures open interest on that day (all expiries, in shares); both must be positive. Higher is
bought.

## The book (fixed now)

Each month, the n stocks with the highest option activity are bought and the n lowest sold in equal rupees over the
expiry week, using round 10's daily futures returns (with its corporate-action checks against share returns) and
`side_cost10` once per side per month. With fewer than 4n scored stocks the month is flat. Judged beyond the market
(Nifty futures over the same days) with the fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Data check (before any fit)

The 54 fit months must have at least 4n scored stocks in at least 90% of months for n = 10, or the round stops.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
