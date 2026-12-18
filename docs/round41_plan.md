# Round 41 plan: stock futures dear against their share, bought, against those cheap, sold

Written and committed before this score was run on any stock future.

In India a short seller has few ways to borrow shares, so most short selling happens in stock futures. When many traders want to be short, they sell the future and push it below the share's own price, net of the interest that should keep it above. Miller (1977) argued that where short selling is hard, the price reflects the optimists, so shares that many would like to short are dear and later fall. The basis, the future's price over its share's price, is a direct reading of that pressure. Round 10 tested the spread between the two nearest futures (idea 61), which mixes the same pressure across two months; no round has compared a future with its own share.

Shares that go ex-dividend before expiry have a cheap future for a known reason. That adds noise to the score but no bias to the returns, because the book trades the futures, whose prices already allow for the dividend.

## The bar

Rounds 1 to 40 and the fund test made 104 tests. Round 41 adds 1 idea, so **105 tests**, and a rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 105 = 0.000476**.

## The idea (105), and its grid

Round 10's machine, unchanged: monthly periods from one stock-futures expiry to the next, buy the N highest scores and sell the N lowest in equal rupees, round 10's costs and its rule that a period needs scores for at least 4N stocks.

- **Score:** on the signal day (the expiry day), the log of the period contract's price (round 10's `price`: its close if it traded, else its settlement price) over its share's close that day in round 8's share file, matched by symbol in the EQ, BE or BZ series. All futures in a period share one expiry, so the interest rate and the days to expiry are the same for every stock and are left out of the ranking.
- **Mismatches:** a score beyond ±5% is taken as a corporate action or a bad price and dropped.
- **Side:** buy the dearest futures and sell the cheapest, the side Miller's argument gives. Only this side.
- **Grid:** N = 10 or 20. 2 grid points.

## Data check, fit and test

- **Data check, before the fit:** in the fit years, (a) at least 95% of the futures in round 10's universe on a signal day must find their share's close, (b) at most 2% of the scores may be dropped as mismatches, and (c) at least 90% of fit periods must have 80 or more stocks with a score and a return (4N at N = 20). If (a) or (b) fails, the round stops there and still counts. If only (c) fails, the N = 20 point is dropped and still counted.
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
