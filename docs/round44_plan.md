# Round 44 plan: buy cheap stock futures and sell dear ones at the close where the gap is measured

Written and committed before this score was run on its entry day. **Chosen after rounds 41 to 43, and after looking at why round 42's cheap futures did well in the fit years.**

Round 42 bought the stock futures cheapest against their share and sold the dearest, measured on the expiry day and traded at the next day's close. In the fit years it earned 11% to 14% a year beyond the market after costs, short of the fit bar (t 1.94 at best). The split written after round 43 (`results/round42/split.json`) showed why: the shares of the cheap and dear futures did about the same, and the gain came from the futures closing their gap to the share, which they must do by expiry, since a future settles at its share's price. At the signal the cheap futures stood 1.9% further below their shares than the dear ones, but the book earned only 1.14% a month of it.

Part of that gap is dividends due before expiry, which a future already allows for and which the book cannot earn. Another part may have closed on the day between the signal and the trade. This round measures the gap at the close where the book trades, the day after expiry, so the gap it ranks on is the gap it holds. It keeps everything else from round 42.

The fit years, July 2016 to December 2020, have been seen through rounds 41 and 42 for a closely related score, so its fit is not evidence and only picks a basket size. The test years, January 2021 to November 2026 expiries, have not been run for any score of this kind, and the test there is the only evidence this round can give.

## The bar

Rounds 1 to 43 and the fund test made 107 tests. Round 44 adds 1 idea, so **108 tests**, and a rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 108 = 0.000463**.

## The idea (108), and its grid

Round 10's machine, unchanged, with round 41's score moved to the entry day and its sign reversed:

- **Score:** on the entry day (the day after the expiry, when round 10's book buys and sells at the close), minus the log of the period contract's price (round 10's `price`) over its share's close that day in round 8's share file, matched by symbol in the EQ, BE or BZ series. A gap beyond ±5% is taken as a mismatch and dropped, as in round 41.
- **Book:** buy the N highest scores (the cheapest futures) and sell the N lowest, at that close, until the next expiry; round 10's costs and its rule that a period needs scores for at least 4N stocks.
- **Grid:** N = 10 or 20. 2 grid points.
- **Execution:** NSE's closing price is the average of the last half hour's trades, so a real book would measure the gap shortly before the close and trade into it. Round 10's slippage of 0.05% each way stands for that.

## Data check, fit and test

- **Data check, before the fit:** round 41's (a) and (b) on the entry days of the fit years: at least 95% of the futures in round 10's universe must find their share's close, and at most 2% of the scores may be dropped as mismatches; and (c) at least 90% of fit periods must have 80 or more stocks with a score and a return. If (a) or (b) fails, the round stops there and still counts. If only (c) fails, the N = 20 point is dropped and still counted.
- **Fit:** expiries July 2016 to December 2020. A grid point qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of its periods skipped. Among qualifiers, the highest fit Sharpe ratio is frozen in a commit, with its beta.
- **Test:** expiries January 2021 to November 2026, run once, only if something is frozen, with round 10's checks and round 42's futures-only condition: the frozen rule passes only if it also has a positive mean monthly return beyond the market in the test years when each stock's period return comes from its future's own prices at entry and exit (round 10's return where that growth is below 0.60 or above 1.67, as a split or bonus adjustment).
- **Description only, not a test:** the fit years before costs, and the split of the gain into the shares' own moves and the gap closing, as in `r42split.py`.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit, and the frozen rule if any, committed.
5. Test once, committed as run, if anything was frozen.
6. Write-up.
