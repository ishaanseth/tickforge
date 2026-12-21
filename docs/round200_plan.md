# Round 200 plan: the quarter's losers in the first week of the next quarter

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Fund managers who report holdings at quarter ends sell their losers before the report ("window dressing") and the
selling stops once the quarter turns. Ng and Wang (2004, Journal of Financial Economics, "Institutional trading and
the turn-of-the-year effect") and Lakonishok, Shleifer, Thaler and Vishny (1991) find that the quarter's losers rebound
in the first days of the next quarter. Indian mutual funds report portfolios monthly, but quarter ends also close
their quarterly fact sheets and many institutions' books. Round 184 bought the tax year's losers for all of April and
found nothing; this round holds the quarter's losers for the first five trading days only, at every quarter turn.
This idea was not chosen from a test-year result of this project, so it is idea 290, with a real fit.

## The bar (METHOD rule 4)

289 tests so far; round 200 adds 1 idea, so **290 tests**, and the bar is **0.05 / 290 = 0.000172**, with the
bootstrap and 1.5-times-costs checks.

## The rule

Round 8's universe at each quarter's last month end (March, June, September, December): the 200 most traded eligible
NSE shares. Each is scored by its return over the quarter, from the previous quarter's last month end to this one,
from round 8's adjusted price index, for shares with a close on at least 50 of those days. The N lowest are bought at
the next close (rule 1), against a Nifty futures short of the same value, held with drifting weights for 5 share-file
days, then sold. The book is flat between events, which counts as zero. Round 8's share costs and round 5's Nifty
futures costs. **Grid:** N = 20 or 40. 2 settings, at least 2N scored shares needed.

## Data check (before any fit)

At least 80 scored shares at every fit quarter end, or the round stops.

## Fit and test

- Fit on 2010 to 2020 (44 quarter turns), monthly returns beyond the market with the fit-year beta. A setting
  qualifies with a Newey-West t of at least 2 and more than half the calendar years up; the best fit Sharpe is frozen
  with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
