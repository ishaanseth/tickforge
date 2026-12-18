# Round 49 plan: residual reversal in stock futures

Written and committed before this score was run on any years. Round 8 tested plain one-month reversal on shares (idea 51) and round 10's machine tested a five-day reversal (idea 64); both failed. A share's raw return over a month is mostly the market's and its industry's moves, and Blitz, Huij, Lansdorp and Verbeek (2013) found that reversal measured on what is left after taking out the market is larger and steadier. This round asks whether that holds in Indian stock futures, using round 47's machinery: round 10's book and round 8's share panel.

## The bar

Rounds 1 to 48 and the fund test made 112 tests. Round 49 adds 1 idea, so **113 tests**, and a rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 113 = 0.000442**.

## The idea (113), and its grid

Round 10's machine, unchanged: monthly periods from one stock-futures expiry to the next, buy the N highest scores and sell the N lowest in equal rupees, round 10's costs and its rule that a period needs scores for at least 4N stocks.

- **Score:** on each signal day, each share with a future is matched to round 8's panel as in round 47. Over the 231 trading days that end 21 trading days before the signal day, the share's daily return is regressed on Nifty's daily close-to-close return with an intercept, giving a beta and the residuals' standard deviation. Over the last 21 trading days up to and including the signal day, the residual return is the sum of the share's daily return less beta times Nifty's. The score is minus that sum divided by the residual standard deviation, so the shares that fell most against the market are bought and those that rose most are sold. A share needs a return on at least 90% of the 231 days and on at least 18 of the last 21.
- **Grid:** N = 10 or 20. 2 grid points.

## Data check, fit and test

As in round 47:

- **Data check, before the fit:** at least 90% of fit periods must have 80 or more stocks with a score and a return (4N at N = 20). If not, the N = 20 point is dropped and still counted.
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
