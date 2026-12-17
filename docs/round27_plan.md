# Round 27 plan: round 26's delivery rule at N = 20, tested once

Written and committed before this rule was run on any expiry after December 2020.

Round 26 bought the 20 stock futures whose shares' delivery share had risen most over the last 20 trading days against the last 250, and sold the 20 where it had fallen most, on round 10's long-short book. On expiries July 2016 to December 2020 that earned 9.5% a year beyond the market, up in 4 of 5 years, with a Newey-West t of 1.90 (13.4% a year before costs). Its plan needed a t of at least 2, so nothing was frozen and nothing was tested. N = 10 earned 4.7% (t 0.74).

**I chose this round after seeing those numbers, and I chose N = 20 because it was the better of round 26's two settings.** That choice is a test of its own, counted here, and the only defence is the years no one has looked at: expiries January 2021 to November 2026, which no round has run this score on.

## The bar

Rounds 1 to 26 and the fund test made 90 tests. Round 27 adds 1, so **91 tests**, and the rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 91 = 0.000549**.

## The rule

- Round 26's score, code and data, unchanged (amendment 1 included), at N = 20 only.
- The market beta is round 26's fit-year beta for N = 20 (0.0108), frozen in a commit before the test.
- **Test:** expiries January 2021 to November 2026, run once, with round 10's checks: twice the costs, 2021 to 2023 and 2024 on, the book with no market adjustment, and each side against the market.

## Order of work

1. This plan, committed.
2. Code and tests, and the frozen rule, committed.
3. Test once, committed as run.
4. Write-up of rounds 26 and 27 together.
