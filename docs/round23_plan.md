# Round 23 plan: momentum that came in small steps (frog in the pan)

Written and committed before this score was run on any year. Da, Gurun and Warachka (2014) found that US momentum comes almost entirely from winners whose gains arrived as many small daily moves rather than a few big jumps, which they read as investors under-reacting to information that trickles in. Round 8's plain momentum (idea 48) lost money on NSE shares from 2009 to 2016; this asks whether the slow-and-steady winners alone did better. Round 15's steady winners (idea 77) counted up days on stock futures over 120 days without conditioning on momentum, so this score is new.

## The bar

Rounds 1 to 22 and the fund test made 86 tests. Round 23 adds 1 idea, so **87 tests**, and a rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 87 = 0.000575**.

## The idea (87), and its grid

Round 8's machine, unchanged: NSE's 200 most traded shares at each month end, buy the N with the highest score in equal rupees, hedge with Nifty futures, hold a month, round 8's costs.

- **Past return:** each share's return from the month end 12 months back to the last month end, skipping the current month, from round 8's adjusted price index.
- **Information discreteness:** over the same days, the share of down days less the share of up days, times the sign of the past return, as Da, Gurun and Warachka define it. Lower means the move came more continuously. A share needs a close on 80% of those days.
- **Score:** among eligible shares in the top half by past return, minus the discreteness, so the most continuous winners score highest. Shares in the bottom half get no score.
- **Grid:** N = 20 or 40. 2 grid points.

## Data check, fit and test

As in round 18:

- **Data check, before the fit:** at least 90% of fit month ends must have 80 or more scored shares (2N at N = 40). If not, the N = 40 point is dropped and still counted.
- **Fit:** 2009 to 2016. A grid point qualifies with a Newey-West t of at least 2 and money made in more than half the fit years; the highest fit Sharpe ratio among qualifiers is frozen in a commit, with its beta.
- **Test:** 2017 onwards, run once, only if something is frozen. Reported with twice the costs and 2017 to 2021 and 2022 on separately.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit, and the frozen rule if any, committed.
5. Test once, committed as run, if anything was frozen.
6. Write-up.
