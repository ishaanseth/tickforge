# Round 69 plan: same-month seasonality and long-term reversal, fitted on eleven years

Written and committed before any rule of this round was run on any years, under [`METHOD.md`](METHOD.md), on round
66's data (NSE's daily F&O files and round 10's share returns, both from January 2010).

## Where the ideas come from (METHOD rule 3)

- **137. Same-month seasonality:** Heston and Sadka (2008, *Seasonality in the Cross-Section of Stock Returns*) found
  that a stock's return in a calendar month predicts its return in the same month of later years. The score is the
  mean of the share's compounded return in the coming expiry's calendar month in each of the last 5 years with at
  least 80% of that month's days present, needing at least 3 such years. Round 17 ran a related rule on shares on
  2009 to 2016 only, where it lost money; it was never run on 2017 on.
- **138. Long-term reversal:** De Bondt and Thaler (1985) found that the biggest losers over the past three to five
  years beat the biggest winners. The score is minus the share's compounded return over trading days 253 to 756
  before the signal (the three years before the last one), with 80% of them present. Round 38's long-term losers
  (idea 102) were fitted on 2016 to 2020 only, did not qualify and were never run on 2021 on.

No earlier test on 2021 to 2026 shaped either choice.

## The bar (METHOD rule 4)

136 tests so far; round 69 adds 2 ideas, so **138 tests**, and the bar is **0.05 / 138 = 0.000362** for each, with
the bootstrap and 1.5-times-costs checks.

## The book, grid, fit and test

As rounds 66 to 68: round 10's long-short stock futures from the close after each expiry to the next expiry, beyond
the market; N = 10 or 20 (4 grid points in all); fit on expiries February 2013 to December 2020 (both scores need
three years of share returns, and round 66's context starts in January 2010); each frozen rule
tested once on January 2021 to November 2026 under rule 4. Signals use only share returns to the expiry day's close.

## Amendment, before anything ran

The first draft said the fit would start in February 2010 and that share returns went back to 2007. Round 66's
context holds share returns only from January 2010, so neither score exists before 2013; the fit starts in February
2013 instead. Nothing had been run when this was changed.
