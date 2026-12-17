# Round 20 plan: sell the most neglected stock futures, buy Nifty, tested once

Written and committed before this book was run on any year. Round 18 found, on round 8's 2009 to 2016 share years, that buying the 20 shares whose rupee trading had fallen furthest (the last 20 days against the 120 before) lost 16.7% a year against the Nifty after costs, with a Newey-West t of −2.69. Round 19 used the same volume ratio on round 10's stock futures; on its 2016 to 2020 fit years, selling the lowest-ratio futures and adding the market earned +6.5% a year with 10 stocks and +3.9% with 20, after the stock costs but before any Nifty futures cost.

**This round was chosen after seeing rounds 18 and 19**, so both rounds' fit years are not blind here, and round 20's fit years are reported only as a description. The test years, January 2021 to November 2026 expiries, have not been run for any volume-ratio book in any round and are the only evidence this round offers.

## The bar

Rounds 1 to 19 and the fund test made 83 tests. Round 20 adds 1, so **84 tests**, and the rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 84 = 0.000595**.

## The rule, fixed as written (idea 84, no grid)

- Round 10's periods (expiry to expiry), stock futures, period returns and costs, and round 19's score: each share's average rupees traded on NSE's cash market over the last 20 days, against the 120 days before, less one, with 80% of each window's days priced.
- At each expiry, if at least 80 stock futures have a score and a return for the coming period, **sell equal rupee amounts of the 20 with the lowest score**, and **buy Nifty futures** for the same total. Otherwise hold nothing that period.
- 20 stocks, not round 19's better-looking 10, because 20 holds more names and so depends less on a few, and because picking 10 for its fit-year number would be a choice made on seen years. Fixed here, not fitted.
- Costs: round 10's cost of a buy and a sale per rupee of stock futures, plus round 5's Nifty futures cost of a buy and a sale.
- The return beyond the market is the book less a beta times the Nifty futures' return, with the beta estimated on the fit years and fixed for the test, as for every frozen rule.

## Reported with the test

Twice the costs; 2021 to 2023 and 2024 on separately; the book with no market adjustment; the beta seen in the test years; periods held flat. The fit-year result is shown as a description only.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Fit-year description and the frozen beta, committed.
4. Test once, committed as run.
5. Write-up.
