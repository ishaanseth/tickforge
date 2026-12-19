# Round 67 plan: option skew and futures carry, fitted on eleven years

Written and committed before any rule of this round was run on any years, and before round 66's fit was run, under
[`METHOD.md`](METHOD.md). It uses round 66's data: NSE's daily F&O files from January 2010.

## Where the ideas come from (METHOD rule 3)

- **133. Steep put skew, avoided:** Xing, Zhang and Zhao (2010, *What Does the Individual Option Volatility Smirk Tell
  Us About Future Equity Returns?*) found that stocks whose out-of-the-money puts are dearest against at-the-money
  calls earn less. The score is round 10's `skew` (idea 59): minus the gap between the implied volatility of the put
  nearest 95% of the future and the call nearest the money, read on each expiry day from options of the next expiry.
  Round 10 fitted it on 2016 to 2020 only, where it did not qualify; it was never run on 2021 on.
- **134. Futures carry:** Koijen, Moskowitz, Pedersen and Vrugt (2018, *Carry*) found that futures whose curve slopes
  down (the later contract cheaper than the near one, positive carry) earn more. The score is round 10's
  `calendar_spread` with side "low" (idea 61's low side): minus the annualised log gap between the next and the near
  stock future's settlement prices on the expiry day. The direction is the paper's, set here, not fitted. Round 10
  fitted both sides on 2016 to 2020 only; neither qualified and neither was run on 2021 on.

No earlier test on 2021 to 2026 shaped either choice.

## The bar (METHOD rule 4)

132 tests so far; round 67 adds 2 ideas, so **134 tests**, and the bar is **0.05 / 134 = 0.000373** for each, with
the bootstrap and 1.5-times-costs checks.

## The book, grid, fit and test

As round 66: round 10's long-short stock futures from the close after each expiry to the next expiry, beyond the
market; N = 10 or 20 stocks a side (4 grid points in all); fit on expiries February 2010 to December 2020 (t of at
least 2, more than half the years up, at most 10% of months skipped; per idea the best qualifying fit Sharpe frozen
with its beta); each frozen rule tested once on January 2021 to November 2026 under rule 4. A data check of option
coverage by year comes first; a fit year whose median number of stocks with a score is below 40 is reported.
