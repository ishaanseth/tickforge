# Round 25 plan: shares that lagged their usual companions (pairs reversal)

Written and committed before this score was run on any year. Chen, Chen, Chen and Li (2019) paired each US share with the 50 shares whose returns had moved most like it, and found that a share which lagged its companions last month tended to catch up the next month, and one that ran ahead tended to fall back, beyond what plain one-month reversal explains. Round 8's plain one-month reversal on NSE shares lost money, and round 24 found buy-only share books start behind the market, so this round uses round 10's long-short book of stock futures, which buys and sells equal amounts. No earlier round measured a share against its own most similar shares.

## The bar

Rounds 1 to 24 and the fund test made 88 tests. Round 25 adds 1 idea, so **89 tests**, and a rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 89 = 0.000562**.

## The idea (89), and its grid

Round 10's machine, unchanged: monthly periods from one stock-futures expiry to the next, buy the N highest scores and sell the N lowest in equal rupees, round 10's costs and its rule that a period needs scores for at least 4N stocks.

- **Companions:** on each signal day, among the stocks with a future that day, each share's 20 companions are the 20 others whose daily share returns correlated most with its own over the 120 trading days before the last 20. Each pair needs both shares priced on 80% of those days.
- **Score:** the companions' average share return over the last 20 trading days, less the share's own. A high score means the share lagged its companions.
- **Grid:** N = 10 or 20. 2 grid points.
- The 140 days of history mean the first few fit periods have no score, as in round 19.

## Data check, fit and test

As in round 19:

- **Data check, before the fit:** at least 90% of fit periods must have 80 or more stocks with a score and a return (4N at N = 20). If not, the N = 20 point is dropped and still counted.
- **Fit:** expiries July 2016 to December 2020. A grid point qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of its periods skipped. Among qualifiers, the highest fit Sharpe ratio is frozen in a commit, with its beta.
- **Test:** expiries January 2021 to November 2026, run once, only if something is frozen, with round 10's checks: twice the costs, 2021 to 2023 and 2024 on, the book with no market adjustment, and each side against the market.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit, and the frozen rule if any, committed.
5. Test once, committed as run, if anything was frozen.
6. Write-up.
