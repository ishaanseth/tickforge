# Round 61 plan: the month's winners on the day before the monthly expiry

Written and committed before any rule of this round was run on any years. Rounds 59 and 60 found that on the day before the monthly stock expiry, shares trading above their max pain kept rising against those trading below it: 6.5% a year before costs from one day a month, spread evenly across shares rather than bunched at the extremes. A share trades above its max pain mostly when it has risen since its options were written, so the simpler explanation is that the month's winners keep winning on the last day, perhaps as option writers who are short calls on them buy futures to hedge. If so, the month's move itself is a cleaner score, it needs no option data, and it covers every share with futures, which allows a wider book.

**This idea was chosen after seeing rounds 59 and 60's fit years**, so it counts as a new idea, and those years are not new to it. No rule of rounds 59 to 61 has been run on 2021 on.

## The bar

Rounds 1 to 60 and the fund test made 124 tests. Round 61 adds 1 idea, so **125 tests**, and a rule passes only if, on the test years, its mean monthly return is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 125 = 0.0004**. The return is long less short, judged **as it is**.

## The idea (125), and its grid

- **Data:** round 10's stock futures and its split-adjusted share returns (no new files).
- **Expiry days:** round 10's (at least 10 expiring stock futures traded). For each expiry day E with an earlier expiry day A, the signal day S is the trading day before E, if S is after A.
- **The score:** the share's compounded return (round 10's split-adjusted share returns) over the L trading days ending at S's close: L = the whole month (from A's close to S's close) or L = 5 days. A share needs a return on every one of those days.
- **The book:** among shares whose near-month future (expiring at E, round 10's `contract` and `price`) has a price on S and on E, buy the futures of the N highest scores and sell those of the N lowest at S's close, equal weights, and close at E's close. A future's move from S to E that differs from the share's own return over that day by more than 5% is replaced by the share's return (round 10's rule); without a share return, a move beyond 20% leaves the share out. Each side is charged round 10's stock futures costs for a buy and a sale. A month with fewer than 4N shares counts as zero and as skipped.
- **Grid:** L = month or 5 days, N = 20 or 40. 4 grid points.

## Fit and test

- **Fit:** monthly expiries July 2016 to December 2020. A grid point qualifies with a Newey-West t of at least 2, more than half its calendar years up and no more than 10% of months skipped. Among qualifiers, the highest fit Sharpe ratio is frozen in a commit.
- **Test:** expiries January 2021 to November 2026, run once, only if something is frozen. Checks reported with it: twice the costs, 2021 to 2023 and 2024 on separately, each side alone, and the share of months up.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Fit, and the frozen rule if any, committed.
4. Fit years before costs (description only).
5. Test once, committed as run, if anything was frozen.
6. Write-up.
