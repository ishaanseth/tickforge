# Round 16 plan: betting against beta, beta-neutral, tested once

Written and committed before this book was run on any year. Round 15's betting-against-beta book (60-day beta, 10 stocks a side) earned 23.9% a year beyond the market on the 2016 to 2020 fit years with a Newey-West t of 1.93, just short of the 2 its plan required, and was not tested. Its equal-rupee book leaned against the market (a beta of −1.06), which Frazzini and Pedersen (2014) avoid by scaling each side to a beta of one.

**This round was chosen after seeing round 15's fit years**, so those years are not blind here and are reported only as a description. The test years, January 2021 to November 2026 expiries, have not been run for any betting-against-beta book and are the only evidence this round offers.

## The bar

Rounds 1 to 15 and the fund test made 77 tests. Round 16 adds 1, so **78 tests**, and the rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 78 = 0.000641**.

## The rule, fixed as written (idea 78, no grid)

- Round 10's periods, stocks, period returns and costs, and round 15's score: each stock's beta to the Nifty future over the last 60 days with a share return, needing 48 of them.
- Buy the 10 lowest-beta stock futures and sell the 10 highest, as in round 15.
- Each beta is shrunk as Frazzini and Pedersen do: 0.6 × beta + 0.4. The long side is held at 1 / (its average shrunk beta) rupees per rupee of book and the short side at 1 / (its average shrunk beta), with each average floored at 0.25, so each side has a beta of about one and the book about zero.
- Costs are round 10's per rupee traded, times each side's size.
- The beta used to measure return beyond the market is estimated on the fit years, as for every frozen rule, and fixed for the test.

## Reported with the test

Twice the costs; 2021 to 2023 and 2024 on separately; the book with no market adjustment; the average size of each side. The fit-year result is shown as a description only.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Fit-year description and the frozen beta, committed.
4. Test once, committed as run.
5. Write-up.
