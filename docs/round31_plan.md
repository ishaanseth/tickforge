# Round 31 plan: stock futures near their 52-week high against those far below it

Written and committed before this score was run on any stock future.

George and Hwang (2004) found that US shares trading close to their 52-week high kept beating shares far below theirs, and that this explained much of momentum: traders anchor to the high and are slow to believe good news that would carry a share through it. The signal changes slowly, so the book trades little. No round has used it: rounds 8, 23 and 24 sorted on past returns, not on the distance from a high.

*Correction, 18 December 2026, after the fit:* that sentence is wrong. Round 6 (idea 38) tested nearness to the 52-week high on sector indices and round 8 (idea 52) on buy-only share baskets; neither qualified. This round is still a separate idea, on a long-short book that neither used, and it counts toward the bar as idea 95 either way.

## The bar

Rounds 1 to 30 and the fund test made 94 tests. Round 31 adds 1 idea, so **95 tests**, and a rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 95 = 0.000526**.

## The idea (95), and its grid

Round 10's machine, unchanged: monthly periods from one stock-futures expiry to the next, buy the N highest scores and sell the N lowest in equal rupees, round 10's costs and its rule that a period needs scores for at least 4N stocks.

- **Score:** each stock future's own share, from round 8's share files matched by symbol as in rounds 26 and 30. Build a price index over the last 250 share-file days up to and including the signal day from the daily returns (the close over the file's previous close, which NSE adjusts for splits and bonuses), counting a day with no return as no move. The score is the index on the signal day over its highest value in those 250 days, so 1 means at the high. A share needs returns on 200 of the 250 days.
- **Side:** buy the closest to the high and sell the furthest below it, the side the paper gives. Only this side.
- **Grid:** N = 10 or 20. 2 grid points.

## Data check, fit and test

As in rounds 19 and 25 to 30:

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
