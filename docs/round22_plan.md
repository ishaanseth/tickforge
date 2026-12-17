# Round 22 plan: the moon study's own rule, tested once

Written and committed before this rule was run on any day from 2017. Round 21 tried four moon rules on Nifty futures. None qualified, but all four made money beyond the market on 2007 to 2016, and on the Sensex from 1997 to 2007. Long near new moons and short near full moons, 7 days each way, made 5.7% a year beyond the market on 2007 to 2016 (t 0.91) and 17.3% a year beyond the Sensex on 1997 to 2007.

**This round was chosen after seeing round 21's fit and pre-sample years**, so those years are not blind here. The rule is the one Yuan, Zheng and Zhu (2006) used, the 15 days around each new moon against the 15 days around each full moon, so it is the paper's design and not only round 21's best number. The test years, 1 Jan 2017 to 16 Dec 2026, have not been run for any moon rule and are the only evidence this round offers.

## The bar

Rounds 1 to 21 and the fund test made 85 tests. Round 22 adds 1, so **86 tests**, and the rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 86 = 0.000581**.

## The rule, fixed as written (idea 86, no grid)

- Round 21's moon age, unchanged: the mean synodic month from Meeus's mean new moon of 6 Jan 2000, at India's close.
- Long Nifty futures, close to close, on days within 7 days of a new moon; short on days within 7 days of a full moon; flat on the few days in neither.
- Round 5's machine, costs at 2026 rates and carry of 5% a year.
- The beta used for the return beyond the market is the one round 21 estimated for this rule on 2007 to 2016, fixed for the test.

## Reported with the test

As in round 5: twice the costs, a carry of 3% and 7%, and 2017 to 2021 and 2022 on separately.

## Order of work

1. This plan, committed.
2. Code and tests, and the frozen rule taken from round 21's fit, committed.
3. Test once, committed as run.
4. Write-up.
