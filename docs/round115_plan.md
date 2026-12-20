# Round 115 plan: expiry-day straddles on both indexes together

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 105's
cache and downloads nothing.

## Where the idea comes from (METHOD rule 3)

**This idea was chosen after round 114**, which sold the at-the-money straddle at the open of each expiry day and
held it to settlement: after costs the Nifty made 3.4% a year (t 1.81) and Bank Nifty 6.0% (t 1.92), each up in 4 of
5 fit years, both just short of the t of 2 the rules ask. The two indexes expire on different days for most of the
period, so a book holding both diversifies the same premium (Agarwal, Ghosh, Prabhala and Zhao 2025 on retail
expiry-day buying). The fit years are therefore not unseen for this trade; it is counted as a new test. The test years
2021 to 2026 have not been looked at for any expiry-day trade. It is idea 202.

## The bar (METHOD rule 4)

201 tests so far; round 115 adds 1 idea, so **202 tests**, and the bar is **0.05 / 202 = 0.000248**.

## The trade (fixed now)

Round 114's trade exactly on each index, unchanged (strike nearest the future's open, sold at the open, settled at the
expiring future's close, round 9's charges on the sale, no hedge, each trade's profit over the future's open). The
book's return in a calendar month is the mean of the two indexes' monthly returns, or the one index's return in a month
where only one traded. One setting, no grid.

## Fit and test

Fit: July 2016 to December 2020, round 9's qualifying rule (a Newey-West t of at least 2 and more than half the years
up). If it qualifies it is frozen and runs once on January 2021 to December 2026, and passes only on rule 4 (mean month
above zero, more than half the years up, one-sided p below the bar). Reported with the test: twice the costs, 2021 to
2023 and 2024 on separately, and each index alone.
