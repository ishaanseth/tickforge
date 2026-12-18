# Round 58 plan: index futures away from "max pain" on the day before expiry

Written and committed before any rule was run on expiries from January 2021 on. Round 57 bought or sold index futures toward max pain before each Nifty and Bank Nifty option expiry. On the fit years (expiries June 2016 to December 2020) the day before expiry went the other way: trading toward max pain lost 10.0% a year after costs and 6.9% before them, with a Newey-West t of −3.88, no year up and 40% of 322 trades winning. Three days out there was no pattern either way. A plausible reason is that option sellers who are short near the money hedge by trading with the move into expiry, which pushes the index away from the strikes where their losses are smallest, rather than toward them.

**This rule was chosen after seeing those fit years**, so it is a new idea and the fit years can't be used to judge it. Idea 106 (buying cheap futures and selling dear ones, after idea 105's fit) set the same precedent. It is frozen here with no tuning and tested once on expiries from January 2021 on, which no rule in round 57 or here has touched.

## The bar

Rounds 1 to 57 and the fund test made 121 tests. Round 58 adds 1 idea, so **122 tests**, and the rule passes only if, on the test years, its mean monthly return is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 122 = 0.000410**. The return is judged **as it is**: the book is long or short index futures, so there is no market adjustment.

## The rule (122), frozen

- **Data:** the same as round 57: NSE's daily F&O files for Nifty and Bank Nifty option open interest by strike and the near-month index future's close, and round 5's index closes.
- **Max pain:** as in round 57, on the trading day 1 file before each option expiry E.
- **The trade:** at that day's close, if max pain is above the index's close, **sell** the near-month index future; if below, **buy** it (threshold 0). Close at E's close. Costs: round 5's index futures charges on both trades.
- **The book:** each index has half the capital, and a month's return is the average of the two sleeves' summed trade returns, as in round 57. Every expiry, weekly and monthly, is used.
- **No grid and no fit:** days before = 1 and threshold = 0 are the round 57 setting that showed the pattern, so nothing is tuned.

## Test and checks

- **Test:** expiries January 2021 to November 2026, run once.
- **Checks reported with it:** twice the costs, 2021 to 2023 and 2024 on separately, each index alone, and the share of trades that made money.
- **Description only, not a test:** the same rule on the fit years, which is round 57's result with its sign flipped.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. The test, run once and committed as run.
4. Write-up.
