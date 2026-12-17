# Round 30 plan: the least traded stock futures against the most traded

Written and committed before this score was run on any stock future.

Amihud (2002) measured how illiquid a share is by how far its price moves per rupee traded, the average of each day's absolute return over the value traded that day, and found that US shares that were harder to trade earned more, as pay for that difficulty. Studies of Indian shares report the same. No round has scored shares by this measure: rounds 18 and 19 used the change in trading, not its level against price moves.

## The bar

Rounds 1 to 29 and the fund test made 93 tests. Round 30 adds 1 idea, so **94 tests**, and a rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 94 = 0.000532**.

## The idea (94), and its grid

Round 10's machine, unchanged: monthly periods from one stock-futures expiry to the next, buy the N highest scores and sell the N lowest in equal rupees, round 10's costs and its rule that a period needs scores for at least 4N stocks.

- **Score:** each stock future's own share, from round 8's share files matched by symbol as in round 26: the mean, over the last 250 share-file days up to and including the signal day, of the day's absolute return over the rupees traded that day. Days the share did not trade are skipped. A share needs 200 of the 250 days.
- **Side:** buy the least liquid (highest score) and sell the most liquid, the side the theory gives. Only this side.
- **Grid:** N = 10 or 20. 2 grid points.
- **Costs:** round 10 charges every stock future the same cost, so this book's costs are likely understated on the bought side. The test's twice-the-costs check is the guard.

## Data check, fit and test

As in rounds 19 and 25 to 29:

- **Data check, before the fit:** at least 90% of fit periods must have 80 or more stocks with a score and a return (4N at N = 20). If not, the N = 20 point is dropped and still counted.
- **Fit:** expiries July 2016 to December 2020. A grid point qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of its periods skipped. Among qualifiers, the highest fit Sharpe ratio is frozen in a commit, with its beta.
- **Test:** expiries January 2021 to November 2026, run once, only if something is frozen, with round 10's checks.
- **Description only, not a test:** the fit years before costs.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit, and the frozen rule if any, committed.
5. Test once, committed as run, if anything was frozen.
6. Write-up.
