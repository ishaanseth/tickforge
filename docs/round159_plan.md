# Round 159 plan: slow reaction to the rupee

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Bartov and Bodnar (1994, Journal of Finance, "Firm valuation, earnings expectations, and the exchange-rate exposure
effect") found that US firms with currency exposure react to dollar moves with a lag: last quarter's change in the
dollar predicts their abnormal returns now, because investors take time to work out what a currency move does to
earnings. Driesprong, Jacobsen and Maat (2008) found the same slow reaction to oil prices. Indian exporters (IT,
pharma) and importers (oil marketers, airlines) are exposed to the rupee in opposite ways. This round predicts each
share's next month from its measured exposure to the dollar-rupee rate times the rate's change over the past month.
Round 86 timed the whole Nifty with the dollar index; no round has used each share's own rupee exposure. This idea
was not chosen from a test-year result of this project, so it is idea 249, with a real fit.

## The bar (METHOD rule 4)

248 tests so far; round 159 adds 1 idea, so **249 tests**, and the bar is **0.05 / 249 = 0.000201**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 133's split-adjusted share returns matched to stock-futures symbols, round 5's Nifty closes, and round 6's
dollar-rupee closes from Yahoo Finance. Yahoo dates a currency bar by a day that ends after India's close, so, as in
round 6, a share-file day uses the dollar-rupee close of the previous Yahoo date only. A signal read at the close of
expiry day t trades at the close of day t + 1 (rule 1).

## The score (fixed now)

- On each share-file day, the rupee move x is the log change in the latest dollar-rupee close dated before that day
  (a rise means a weaker rupee).
- Exposure: over the last 252 share-file days ending at t, regress the share's daily return on the Nifty's daily
  return and x, with a constant, by least squares (at least 200 days with all three); b is the coefficient on x.
- Score = b times the sum of x over the last 21 share-file days. Higher is bought: shares whose exposure says the
  past month's rupee move should have helped them, and the reverse.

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
