# Round 76 plan: dear against cheap stock futures

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md), on round 66's data.

## Where the idea comes from (METHOD rule 3)

Round 75's churn score turned out to measure lot size, and so share price, because NSE's older files count futures
trading in contracts and open interest in shares. Read that way, its fit said that on 2010 to 2020 the cheapest stock
futures lost about a third a year against the dearest. That fits Birru and Wang (2016, *Nominal Price Illusion*):
investors overrate how far a low-priced share can rise, overpay for it, and it earns less. Round 8 ran a related rule
on shares on 2007 to 2016 only (idea 53), where it did not qualify; it was never run on 2017 on.

**This idea was chosen after seeing round 75's fit years**, so it is a new idea (150) and those years are not new to
it: the fit below is a formality that fixes N and the beta, and the test on 2021 to 2026 is its only real evidence. No
test on 2021 to 2026 shaped it.

## The bar (METHOD rule 4)

149 tests so far; round 76 adds 1 idea, so **150 tests**, and the bar is **0.05 / 150 = 0.000333**, with the
bootstrap and 1.5-times-costs checks.

## The idea (150), book, grid, fit and test

- **The score, on each monthly expiry day E:** the price of the stock's next-expiry future at E's close (round 10's
  `contract` and `price`). The book buys the dearest and sells the cheapest.
- **The book:** round 10's long-short stock futures from the close after E, N = 10 or 20, beyond the market. Fit on
  expiries February 2010 to December 2020 (t of at least 2, more than half the years up, at most 10% skipped; the
  best fit Sharpe frozen with its beta); tested once on January 2021 to November 2026 under rule 4.
