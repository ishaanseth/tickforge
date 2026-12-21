# Round 201 plan: the month's losers in stock futures over the first week of the next month

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 200 found, on its fit years 2010 to 2020, that the 200 most traded NSE shares that fell most over a quarter beat
the Nifty by 4.6% a year before costs (t 2.70, beta near zero) over the first five trading days of the next quarter,
the window-dressing bounce of Lakonishok, Shleifer, Thaler and Vishny (1991) and Ng and Wang (2004); buying and
selling shares took half of it. Indian mutual funds publish their portfolios every month, not only every quarter, so
the same selling of losers may come before every month end. Stock futures cost about a third as much to trade as
shares. This round buys the month's losers through their futures for the first five days of each month. It was chosen
from round 200's fit result, not from any test year, so it is idea 291, with a real fit.

## The bar (METHOD rule 4)

290 tests so far; round 201 adds 1 idea, so **291 tests**, and the bar is **0.05 / 291 = 0.000172**, with the
bootstrap and 1.5-times-costs checks.

## The rule

- **Signal day t:** the last NSE F&O file day of each calendar month. Each share with a stock future that day is scored
  by its share return over the month (round 134's share returns over the file days after the previous month's signal
  day, up to and including t, at least 15 present).
- **Trade:** buy the futures of the N lowest-scored shares at the close of day t + 1 (rule 1), each in the contract
  with the nearest expiry on or after day t + 6, and sell them at the close of day t + 6 (five file days later), against
  a Nifty futures short of the same total value over the same days. Futures prices are round 10's (`price`); a share
  whose contract lacks a price on either day is dropped.
- **Costs:** round 10's stock futures costs on each position and round 5's Nifty futures costs on the hedge, one round
  trip each per month. Each month's net return is booked in the month of the sale, beyond the market with the fit-year
  beta, frozen.

**Grid:** N = 10 or 20. 2 settings, at least 4N scored futures needed.

## Data check (before any fit)

At most 10% of fit months may have fewer than 4N scored futures with prices on both days.

## Fit and test

- Fit on months July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
