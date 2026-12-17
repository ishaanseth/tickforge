# Round 24 plan: last month's winners, one fixed rule, tested once

Written and committed before this rule was run on any year. Round 8 tried buying last month's biggest losers among NSE's 200 most traded shares (idea 51), the one-month reversal that US studies find. On 2009 to 2016 it lost 21.1% a year beyond the market with 20 shares (Newey-West t −3.82, up in 1 of 8 years) and 14.3% with 40 (t −2.78). It was not tested, because it lost. In India the last month's losers kept losing, which points the other way: short-term momentum, not reversal. Round 6's sector reversal (idea 35) also lost heavily on NSE's sector indices over 5 and 21 days.

(Amendment 1, before any code: the first version called round 8's result the strongest of any idea in rounds 5 to 23. It is not: round 5's overnight and intraday rules, round 6's sector reversal and round 12's volatility gap had larger t-statistics, all negative.)

**This round was chosen after seeing round 8's fit years**, so 2009 to 2016 are not blind here and are reported only as a description. Buying the winners is not the same book as round 8's losers turned around: it holds different shares and pays its own costs. The test years, 2017 onwards, have not been run for any one-month return score and are the only evidence this round offers.

## The bar

Rounds 1 to 23 and the fund test made 87 tests. Round 24 adds 1, so **88 tests**, and the rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 88 = 0.000568**.

## The rule, fixed as written (idea 88, no grid)

- Round 8's machine, unchanged: at each month end, NSE's 200 most traded shares; buy N in equal rupees, hedged with Nifty futures, held a month, round 8's costs.
- Score: each share's return over the month just ended, from round 8's adjusted price index, highest first (round 8's losers score with its sign turned around).
- **N = 40**, not 20, so the number of shares is not picked by which of round 8's two fit numbers was larger, and 40 holds more names.
- The beta used for the return beyond the market is estimated for this rule on 2009 to 2016 and fixed for the test.

## Reported with the test

As in round 8: twice the costs, 2017 to 2021 and 2022 on separately, the return before the market adjustment, and turnover.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Fit-year description and the frozen beta, committed.
4. Test once, committed as run.
5. Write-up.
