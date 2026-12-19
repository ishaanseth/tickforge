# Round 80 plan: following clients' index futures positioning

Written and committed before this rule was run on the test years, under [`METHOD.md`](METHOD.md), on round 79's data.

## Where the idea comes from (METHOD rule 3)

Round 79 read clients' index futures positioning the way Indian commentary does, as a sign to fade. Over a 20-day
median that lost 13.6% a year after costs on 2012 to 2020 (t −3.78), so the opposite rule did well on those years:
when clients' long share rose above its recent level, the Nifty tended to rise over the next days. One plausible
reason is that clients are mostly the other side of FIIs, and FIIs' index futures are often hedges they put on after
falls and lift after rises.

**This idea was chosen after seeing round 79's fit years**, so it is a new idea (159) and those years are not new to
it: the fit below is a formality that fixes N and the beta, and the test on 2021 to 2026 is its only real evidence. No
test on 2021 to 2026 shaped it.

## The bar (METHOD rule 4)

158 tests so far; round 80 adds 1 idea, so **159 tests**, and the bar is **0.05 / 159 = 0.000314**, with the
bootstrap and 1.5-times-costs checks.

## The idea (159), book, grid, fit and test

- **The reading:** clients' index futures longs over longs plus shorts, from NSE's daily participant file. Long the
  Nifty near future when it is above its median of the previous 20 days, short when below.
- **The book:** round 79's, unchanged: the Nifty near future from the close after the file (rule 1), rolled at expiry,
  with round 5's costs, beyond its buy-and-hold future with beta frozen at fit.
- **Grid:** held 1 day or read every 5 days. 2 settings.
- **Fit** on April 2012 to December 2020 (a formality: t of at least 2, more than half the years up, at most 10% of
  months skipped; the best fit Sharpe frozen with its beta), then **one test** on January 2021 to November 2026
  under rule 4.
