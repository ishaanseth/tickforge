# Round 167 plan: closes above the day's midpoint, ranked against beta

Written and committed before this rule was run on any years beyond round 149's fit, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 149 bought the stock futures whose shares had kept closing below the middle of the day's high-low range over
the past month and sold those that closed above it. On 2016 to 2020 it lost 20.0% a year before costs with 10 a side
(t -1.23), the reverse of Johnston (2019). Its fit-year beta was +0.47, so the shares it bought were the high-beta
ones, and the reversed book would have been short beta. Rounds 143, 156 and 166 each qualified on 2016 to 2020 with a
fit-year beta near -0.5 and then failed their tests: those years rewarded books that sold high-beta shares. This
round takes round 149's reversed score as a new idea, but ranks it against beta: each period the score is
regressed across stocks on each stock's beta, and only the part beta does not explain is used, so the book is not a
bet on low-beta shares. It was chosen from round 149's fit result, the betas of rounds 143, 156 and 166 (their test
results showed only that such books failed, not which signal to use), and from nothing in the test years for this
score (round 149 tested nothing). Its fit is round 149's years, so it says less than a fresh one. It is idea 257.

## The bar (METHOD rule 4)

256 tests so far; round 167 adds 1 idea, so **257 tests**, and the bar is **0.05 / 257 = 0.000195**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 149's daily midpoint gaps from the NSE share files (2014 on), round 133's split-adjusted share returns and
round 5's Nifty closes. A signal read at the close of expiry day t uses data up to and including day t and trades at
the close of day t + 1 (rule 1).

## The score (fixed now)

- Raw score: minus round 149's score, that is the mean over the last 21 share-file days of ln(close / ((high + low) /
  2)), with at least 15 valid days.
- Beta: the slope of the share's daily return on the Nifty's over the last 252 share-file days (at least 200 days
  with both).
- Each period, across the stocks with both, regress the raw score on beta with a constant by least squares; the score
  is the residual. Higher is bought.

## The book (fixed now)

Round 10's monthly long-short stock-futures book through `futbook.run`: the n highest scores bought and the n lowest
sold in equal rupees from the next close to the next expiry, with round 10's costs, judged beyond the market with the
fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Data check (before any fit)

The 54 fit periods must have at least 4n scored stocks in at least 90% of periods for n = 10, or the round stops.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
