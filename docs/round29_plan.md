# Round 29 plan: how much of each stock future was rolled over

Written and committed before this score was run on any stock future.

On the day a month's stock futures expire, Indian traders who want to keep a position close the expiring contract and open the next one. Brokers' expiry notes quote each stock's **rollover**: the open interest in the later contracts as a share of all its open interest, read on expiry day, and compare it with the stock's own usual rollover. A higher rollover than usual is read as traders keeping their bets; which way the bets point is not in the figure. Round 10 tested two open-interest desk rules (ideas 60 and 63, built on the change in open interest over 5 or 20 days with the price move) and the futures calendar spread (idea 61, the price gap between contracts). No round has used the rollover itself.

## The bar

Rounds 1 to 28 and the fund test made 92 tests. Round 29 adds 1 idea, so **93 tests**, and a rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 93 = 0.000538**.

## The idea (93), and its grid

Round 10's machine, unchanged: monthly periods from one stock-futures expiry to the next, signal on the expiry day, buy the N highest scores and sell the N lowest in equal rupees, round 10's costs and its rule that a period needs scores for at least 4N stocks.

- **Rollover:** on an expiry day, a stock's open interest in contracts expiring after that day, as a share of its open interest in all its contracts that day, from round 10's futures files. It needs positive total open interest.
- **Score:** the rollover on the signal day less the mean of the stock's rollovers on the 3 expiry days before it. A stock needs all 3.
- **Side:** buy the stocks rolled over most above their usual and sell those most below, or the reverse. Both are in the grid, so both count.
- **Grid:** side high or low; N = 10 or 20. 4 grid points.

## Data check, fit and test

As in rounds 19, 25, 26 and 28:

- **Data check, before the fit:** at least 90% of fit periods must have 80 or more stocks with a score and a return (4N at N = 20). If not, the N = 20 points are dropped and still counted.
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
