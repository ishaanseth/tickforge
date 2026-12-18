# Round 50 plan: four stock-futures signals combined

Written and committed before this combination was run on any years. **Chosen after seeing the parts' fits**, which is said here. Four scores on round 10's book of stock futures pointed the right way on the fit years without reaching a t of 2, and none was run on 2021 onwards:

- 75, betting against beta with a 60-day beta (round 15): 23.9% a year, t 1.93, 4 of 5 years up at N = 10.
- 76, lottery stocks (round 15): 10.9% a year, t 1.27, at N = 10.
- 111, residual momentum (round 47): 15.7% a year, t 1.45, at N = 10.
- 113, residual reversal (round 49): 1.1% a year, t 0.11, at N = 10, and about 5% before costs.

Each is weak alone. Signals that are not closely related add up: an equal mix of them earns about the average return with less risk than any one of them, which is how most quant managers combine factors (Asness, Moskowitz and Pedersen 2013 combine value and momentum the same way). Because the parts' fit results are known, the fit years here are not blind and the fit is only a check. The test years, from 2021, have not been seen for any of the four.

## The bar

Rounds 1 to 49 and the fund test made 113 tests. Round 50 adds 1 idea, so **114 tests**, and a rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 114 = 0.000439**.

## The idea (114), and its grid

Round 10's machine, unchanged: monthly periods from one stock-futures expiry to the next, buy the N highest scores and sell the N lowest in equal rupees, round 10's costs and its rule that a period needs scores for at least 4N stocks.

- **Score:** on each signal day, among the shares with a future that have all four scores, each score is turned into its rank divided by the number of such shares, so each runs from near 0 to 1 with the higher end the one its idea buys. The combined score is the plain average of the four, with no weights fitted. The four scores are exactly as their rounds defined them: round 15's minus the 60-day beta and minus the largest daily gain in 21 days, from round 10's share returns, and rounds 47 and 49's scores from round 8's share panel.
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
