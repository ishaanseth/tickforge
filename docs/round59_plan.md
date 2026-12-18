# Round 59 plan: stock futures and max pain before the monthly expiry

Written and committed before any stock option open interest was read for this round or any rule was run. Rounds 57 and 58 found that on the day before an index option expiry the Nifty and Bank Nifty moved away from max pain: on 2016 to 2020 and again on 2021 to 2026 before costs, though costs took the gain. An index gives only two bets per expiry. NSE's stock options expire monthly on about 180 shares at once, so one expiry gives many bets, and a long-short book can be market neutral. US studies find shares with listed options cluster at strikes on expiry days (Ni, Pearson and Poteshman 2005), while the Indian index result points the other way, so the direction is part of the grid.

**What has been seen before.** Round 10 used stock options for an implied volatility spread, skew, open interest build-up and the put-call ratio, all over a whole month. Stock option open interest by strike near expiry, and max pain for shares, have not been used on any years.

## The bar

Rounds 1 to 58 and the fund test made 122 tests. Round 59 adds 1 idea, so **123 tests**, and a rule passes only if, on the test years, its mean monthly return is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 123 = 0.000407**. The return is the long side less the short side, judged **as it is**, with no market adjustment.

## The idea (123), and its grid

- **Data:** NSE's daily F&O files (already downloaded for rounds 9 and 10), read again for every stock option of each share's nearest expiry (strike, call or put, open interest) and each stock future's close, settlement price and contracts traded, on the days within 7 calendar days before a monthly stock expiry. An expiry day is one where at least 10 expiring stock futures traded (round 10's rule).
- **Max pain:** for each share, on the trading day D files before the expiry day, the strike among the listed strikes of that expiry that minimises the sum over calls of open interest times max(K − strike, 0) plus the sum over puts of open interest times max(strike − K, 0). Found only if at least 5 strikes have open interest above and 5 below the future's close that day.
- **The gap:** max pain over the near-month future's close, less 1.
- **The book:** on that day, with at least 4N shares found, score each share by the gap times the direction (+1 toward max pain, −1 away from it). Buy the near-month futures of the N highest scores and sell those of the N lowest, equal weights, at that day's close, and close at the expiry day's close (round 10's `price`: the close if the contract traded, else the settlement price). A share whose future moves more than 20% between the two is left out of the book and counted. Each side is charged round 10's stock futures costs for a buy and a sale. A month with fewer than 4N shares found counts as zero and as skipped.
- **Grid:** D = 1 or 3 trading days before expiry, direction toward or away, N = 20. 4 grid points.

## Data check, fit and test

- **Data check, before the fit:** the median number of shares with max pain found per fit month must be at least 80 (4N) for each D, and no more than 10% of fit months may be skipped.
- **Fit:** monthly expiries July 2016 to December 2020. A grid point qualifies with a Newey-West t of at least 2, more than half its calendar years up and no more than 10% of months skipped. Among qualifiers, the highest fit Sharpe ratio is frozen in a commit.
- **Test:** expiries January 2021 to November 2026, run once, only if something is frozen. Checks reported with it: twice the costs, 2021 to 2023 and 2024 on separately, each side alone, and the share of months up.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Reading the F&O files and the data check, committed.
4. Fit, and the frozen rule if any, committed.
5. Fit years before costs (description only).
6. Test once, committed as run, if anything was frozen.
7. Write-up.
