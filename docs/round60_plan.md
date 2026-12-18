# Round 60 plan: stock futures away from max pain, fewer and more extreme shares

Written and committed before any rule was run on expiries from January 2021 on, and before any book other than round 59's 20 a side was run on any years. Round 59 found shares move away from their own max pain on the day before the monthly stock expiry: the book away from max pain, 20 shares a side, made 6.6% a year before costs (t 4.07) on 2016 to 2020, but costs of about 0.32% a month left 2.8% (t 1.74), short of the fit's bar. Costs are charged per rupee whatever the number of shares, so if the move is larger for shares further from max pain, a book of fewer, more extreme shares keeps more of it.

**This idea was chosen after seeing round 59's fit years**, so it counts as a new idea. Its direction (away) and day (1 trading day before expiry) are fixed from round 59; only the number of shares a side is fitted, on the same fit years, which are therefore not new to it. No rule of round 59 or here has been run on 2021 on.

## The bar

Rounds 1 to 59 and the fund test made 123 tests. Round 60 adds 1 idea, so **124 tests**, and a rule passes only if, on the test years, its mean monthly return is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 124 = 0.000403**. The return is long less short, judged **as it is**.

## The idea (124), and its grid

- **Everything as round 59** (data, max pain, gap, costs, the 20% move rule, the expiry close), with direction away from max pain and D = 1.
- **The book:** buy the near-month futures of the N shares whose max pain is furthest below the future's close and sell the N whose max pain is furthest above it. A month with fewer than 4N shares found counts as zero and as skipped.
- **Grid:** N = 5, 10 or 20. 3 grid points; N = 20 is round 59's own book.

## Fit and test

- **Fit:** monthly expiries July 2016 to December 2020. A grid point qualifies with a Newey-West t of at least 2, more than half its calendar years up and no more than 10% of months skipped. Among qualifiers, the highest fit Sharpe ratio is frozen in a commit.
- **Test:** expiries January 2021 to November 2026, run once, only if something is frozen. Checks reported with it: twice the costs, 2021 to 2023 and 2024 on separately, each side alone, and the share of months up.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Fit, and the frozen rule if any, committed.
4. Fit years before costs (description only).
5. Test once, committed as run, if anything was frozen.
6. Write-up.
