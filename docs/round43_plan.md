# Round 43 plan: stock futures with little speculative trading, bought, against those with much, sold

Written and committed before this score was run on any stock future.

In India far more rupees change hands in a stock's futures than in the share itself, and most of that futures trading is short-term and leveraged. A stock whose futures trade heavily against its share is one that speculators are crowding into. Rounds 41 and 42 found, in the fit years, that futures priced dear against their share lagged the cheap ones, which fits crowded leveraged buying doing badly. **That finding shaped the choice of side here**, and this round uses the same fit years, so its fit is not independent of rounds 41 and 42; the test years, 2021 to 2026, have still not been run for any futures score of this kind. No round has used the futures' traded value: rounds 18 and 19 used the share's own trading against its past.

## The bar

Rounds 1 to 42 and the fund test made 106 tests. Round 43 adds 1 idea, so **107 tests**, and a rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 107 = 0.000467**.

## The idea (107), and its grid

Round 10's machine, unchanged: monthly periods from one stock-futures expiry to the next, buy the N highest scores and sell the N lowest in equal rupees, round 10's costs and its rule that a period needs scores for at least 4N stocks.

- **Futures value:** from NSE's F&O files, the rupees traded in all of a symbol's stock futures each day (the old files' `VAL_INLAKH` times 100,000; the new files' `TtlTrfVal`, which is in rupees, checked on RELIANCE across the July 2024 change of format), summed over the 20 F&O file days up to and including the signal day.
- **Share value:** round 8's rupees traded in the symbol's share, matched by symbol as in rounds 19 and 30, summed over round 8's share-file days in the same span. A share needs a value on at least 15 of those days.
- **Score:** minus the log of futures value over share value, so the stocks with the least speculative trading score highest. Buy the N highest, sell the N lowest. Only this side.
- **Grid:** N = 10 or 20. 2 grid points.

## Data check, fit and test

- **Data check, before the fit:** in the fit years, (a) at least 95% of the futures in round 10's universe on a signal day must have a score, and (c) at least 90% of fit periods must have 80 or more stocks with a score and a return (4N at N = 20). If (a) fails, the round stops there and still counts. If only (c) fails, the N = 20 point is dropped and still counted.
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
