# Round 55 plan: weights learned from past months

Written and committed before this rule was run on any years. Round 50 averaged four stock-futures signals with equal weights; it fitted well on 2016 to 2020 and lost money from 2021. Fixed weights chosen on the fit years cannot follow a change. This round lets the data set the weights as it goes: each month, regress the period's futures returns on the four signals' ranks across stocks, and score stocks with the average of all earlier months' slopes (the Fama-MacBeth forecast of Lewellen 2015). A signal that stops working loses weight, and one that turns against itself gets a negative weight.

**What has been seen before.** The four signals' fits on 2016 to 2020, and their equal mix on 2021 onwards (round 50: 0.5% a year), are known. Learned weights have not been run on any years.

## The bar

Rounds 1 to 54 and the fund test made 118 tests. Round 55 adds 1 idea, so **119 tests**, and a rule passes only if, on the test years, its mean monthly return is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 119 = 0.000420**. The return is judged **as it is, with no market adjustment** (beta fixed at 0); the book holds equal rupees long and short. Its beta to the market is reported as a check.

## The idea (119), and its grid

- **The four signals,** as in round 50: round 15's 60-day betting against beta and lottery stocks, round 47's residual momentum and round 49's residual reversal, each turned into ranks divided by the number of stocks among stocks with all four finite, less one half.
- **The slopes:** for each of round 10's monthly periods, an ordinary least squares regression, across the stocks that could be held, of each stock future's gross return over the period on the four centred ranks and a constant. A period's slopes are known at its exit, which is the next period's signal day, so they can be used from the next period on.
- **The score:** each stock's four centred ranks times the average of every earlier period's slopes (at least **12** earlier periods; until then the period is skipped). Round 10's book: long the N highest scores, short the N lowest, equal rupees, round 10's costs.
- **Grid:** N = 10 or 20. 2 grid points.

## Data check, fit and test

- **Data check, before the fit:** the same as round 50's, at least 80 stocks with all four signals in at least 90% of the fit periods.
- **Fit:** expiries up to December 2020, the slopes starting with the first period in June 2016. A grid point qualifies with a Newey-West t of at least 2, more than half its calendar years up and at most 10% of the periods after the warm-up skipped. Among qualifiers, the highest fit Sharpe ratio is frozen in a commit.
- **Test:** expiries January 2021 to November 2026, run once, only if something is frozen, with the slopes still learned from every earlier period. Checks reported with it: twice the costs, 2021 to 2023 and 2024 on separately, the beta to the market, and the average weights at the start and end of the test.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit, and the frozen rule if any, committed.
5. Fit years before costs (description only).
6. Test once, committed as run, if anything was frozen.
7. Write-up.
