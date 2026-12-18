# Round 53 plan: rotating among the futures signals

Written and committed before this rotation was run on any years. Rounds 48 and 50 both fitted well on 2016 to 2020 and failed from 2021, as if what worked changed. Signals that did well over the past year tend to keep doing well for a while, and those that did badly to keep doing badly ("factor momentum", Ehsani and Linnainmaa 2022; Gupta and Kelly 2019). This round holds each month only those of five stock-futures signals whose own returns over the past months were positive, so the mix can change with the times.

**What has been seen before.** The five signals' fits on 2016 to 2020 are known (rounds 15, 47, 49 and 52). Round 50 ran an equal mix of four of them on 2021 onwards and made 0.5% a year, so the test years are not wholly unseen for those four together. None of them has been run alone on 2021 onwards, and this rotation has not been run on any years.

## The bar

Rounds 1 to 52 and the fund test made 116 tests. Round 53 adds 1 idea, so **117 tests**, and a rule passes only if, on the test years, its mean monthly return is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 117 = 0.000427**. After round 50, where adding the market back flattered the fit, the return is judged **as it is, with no market adjustment** (beta fixed at 0); the book holds equal rupees long and short. Its beta to the market is reported as a check.

## The idea (117), and its grid

- **The five signals,** each on round 10's machine with N = 20 a side and round 10's costs, exactly as their rounds defined them: betting against beta with a 60-day beta (idea 75), lottery stocks (76), residual momentum (111), residual reversal (113) and plain momentum (116). A period a signal skips counts as a zero return for it.
- **The rotation:** at each monthly expiry, a signal is held for the coming period if the sum of its net returns over the previous L periods is above zero. The rotation's return is the average of the held signals' returns, and zero if none is held. A period counts only once every signal has L periods behind it.
- **Grid:** L = 6 or 12 periods. 2 grid points.

## Data check, fit and test

- **Data check, before the fit:** each of the five signals must have traded in at least 75% of the fit periods. A signal that fails is dropped from the rotation, and the round goes on with the rest.
- **Fit:** expiries up to December 2020 (from July 2016 for the signals, so the rotation starts after L periods). A grid point qualifies with a Newey-West t of at least 2 and more than half its calendar years up. Among qualifiers, the highest fit Sharpe ratio is frozen in a commit.
- **Test:** expiries January 2021 to November 2026, run once, only if something is frozen, with the lookback reaching back into the fit years. Checks reported with it: twice the costs, 2021 to 2023 and 2024 on separately, the beta to the market, and how often each signal was held.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit, and the frozen rule if any, committed.
5. Fit years before costs (description only).
6. Test once, committed as run, if anything was frozen.
7. Write-up.
