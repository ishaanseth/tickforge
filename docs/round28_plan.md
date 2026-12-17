# Round 28 plan: shares that rise overnight

Written and committed before this score was run on any stock future.

A share's return from one close to the next splits into the move overnight, from the close to the next day's open, and the move during the day, from the open to the close. Aboody, Even-Tov, Lehavy and Trueman (2018) read a US share's overnight returns as a gauge of how keen individual buyers are on it, since orders placed outside market hours fill at the open, and found that high overnight returns carried on in the short run. Lou, Polk and Skouras (2019) found that each part of the return carries on in its own part of the day. In India individual buyers are a large share of trading, which is why this is worth a look. Round 5 tested overnight against intraday holding for the Nifty as a whole (idea 20). No round has scored single shares by their overnight moves.

## The bar

Rounds 1 to 27 and the fund test made 91 tests. Round 28 adds 1 idea, so **92 tests**, and a rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 92 = 0.000543**.

## The idea (92), and its grid

Round 10's machine, unchanged: monthly periods from one stock-futures expiry to the next, buy the N highest scores and sell the N lowest in equal rupees, round 10's costs and its rule that a period needs scores for at least 4N stocks.

- **Overnight move:** on each day, the log of a share's open over the previous close, both from NSE's daily share file for that day (EQ series where a share has more than one), matched to each stock future by the symbol the share carries in that file, as round 10 matched returns. Days with no file for that share, or no open, count as missing.
- **Score:** the sum of the overnight moves over the last 20 share-file days up to and including the signal day. A share needs 15 of the 20.
- **Side:** buy the highest scores and sell the lowest (the overnight keenness carries on), or the reverse (it fades). Both are in the grid, so both count.
- **Grid:** side high or low; N = 10 or 20. 4 grid points.

## Data check, fit and test

As in rounds 19, 25 and 26:

- **Data check, before the fit:** at least 90% of fit periods must have 80 or more stocks with a score and a return (4N at N = 20). If not, the N = 20 points are dropped and still counted.
- **Fit:** expiries July 2016 to December 2020. A grid point qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of its periods skipped. Among qualifiers, the highest fit Sharpe ratio is frozen in a commit, with its beta.
- **Test:** expiries January 2021 to November 2026, run once, only if something is frozen, with round 10's checks: twice the costs, 2021 to 2023 and 2024 on, the book with no market adjustment, and each side against the market.
- **Description only, not a test:** the fit years before costs.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit, and the frozen rule if any, committed.
5. Test once, committed as run, if anything was frozen.
6. Write-up.
