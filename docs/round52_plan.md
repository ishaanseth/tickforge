# Round 52 plan: plain momentum in stock futures

Written and committed before this score was run on round 10's book. Round 8 tested plain twelve-month momentum on shares bought against Nifty (idea 48) and it failed on 2009 to 2016; round 47 tested residual momentum on round 10's book of stock futures. Plain momentum itself, the most studied signal in finance (Jegadeesh and Titman 1993), has never been run on the futures book, which can sell the losers as well as buy the winners. Momentum indices on Indian shares did very well from 2021 to 2024, which is public knowledge and part of why this was chosen; the test years have not been run with this rule.

## The bar

Rounds 1 to 51 and the fund test made 115 tests. Round 52 adds 1 idea, so **116 tests**, and a rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 116 = 0.000431**.

## The idea (116), and its grid

Round 10's machine, unchanged: monthly periods from one stock-futures expiry to the next, buy the N highest scores and sell the N lowest in equal rupees, round 10's costs and its rule that a period needs scores for at least 4N stocks.

- **Score:** the share's compounded daily return, from round 10's share returns, over the 231 trading days that end 21 trading days before the signal day, so the latest month is skipped as usual. A share needs a return on at least 80% of those days (round 15's rule); missing days count as zero.
- **Grid:** N = 10 or 20. 2 grid points.

## Data check, fit and test

As in round 47:

- **Data check, before the fit:** at least 90% of fit periods must have 80 or more stocks with a score and a return. If not, the N = 20 point is dropped and still counted.
- **Fit:** expiries July 2016 to December 2020. A grid point qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of its periods skipped. Among qualifiers, the highest fit Sharpe ratio is frozen in a commit, with its beta.
- **Test:** expiries January 2021 to November 2026, run once, only if something is frozen, with round 10's checks.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit, and the frozen rule if any, committed.
5. Fit years before costs (description only).
6. Test once, committed as run, if anything was frozen.
7. Write-up.
