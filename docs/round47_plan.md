# Round 47 plan: residual momentum in stock futures

Written and committed before this score was run on any of round 10's years. **Chosen after round 46's fit**, which is said here: round 46's residual momentum, buy-only against Nifty, made 3.3% a year on 2009 to 2016 where plain momentum lost money, but costs took about 2.5% a year and its t was below 1. Round 10's book of stock futures buys and sells equal amounts and pays the lower futures costs, so this round asks whether the same score works there. Round 10's fit years (expiries July 2016 to December 2020) overlap round 46's only in 2016, and its test years (2021 on) have not been looked at with this score.

## The bar

Rounds 1 to 46 and the fund test made 110 tests. Round 47 adds 1 idea, so **111 tests**, and a rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 111 = 0.000450**.

## The idea (111), and its grid

Round 10's machine, unchanged: monthly periods from one stock-futures expiry to the next, buy the N highest scores and sell the N lowest in equal rupees, round 10's costs and its rule that a period needs scores for at least 4N stocks.

- **Score:** round 46's, on round 8's share panel. On each signal day, each share with a future is matched to round 8's panel through that day's NSE share file, as round 35 did. Over the 231 trading days that end 21 trading days before the signal day (so the latest month is skipped, as in round 46), the share's daily return is regressed on Nifty's daily close-to-close return with an intercept, and the score is the intercept divided by the residuals' standard deviation. A share needs a return on at least 90% of those days.
- **Grid:** N = 10 or 20. 2 grid points.
- Round 8's panel starts in October 2007, so every fit period has a full window.

## Data check, fit and test

As in round 25:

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
