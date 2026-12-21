# Round 150 plan: sensitivity to India VIX

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Ang, Hodrick, Xing and Zhang (2006, Journal of Finance, "The Cross-Section of Volatility and Expected Returns")
regressed each US stock's daily returns over the past month on the market's return and the daily change in the VIX.
Stocks whose returns rose most when the VIX rose are a hedge against market turmoil, so investors accept less from
them: the stocks with the highest VIX beta earned about 1% a month less than those with the lowest. Round 65 tested
the same paper's idiosyncratic volatility; no round has used a stock's sensitivity to India VIX. This idea was not
chosen from a test-year result of this project, so it is idea 240, with a real fit.

## The bar (METHOD rule 4)

239 tests so far; round 150 adds 1 idea, so **240 tests**, and the bar is **0.05 / 240 = 0.000208**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 133's split-adjusted share returns matched to stock-futures symbols (round 8's calendar); the Nifty 50 and
India VIX daily closes from round 5's Yahoo Finance files. A signal read at the close of expiry day t uses data up to
and including day t and trades at the close of day t + 1 (rule 1).

## The score (fixed now)

On the last w share-file days ending at t, regress the share's daily return on the Nifty's daily return and the
day's change in India VIX (in index points over 100), with a constant, by least squares, using days where all three
are known; at least 80% of the w days are needed. The score is minus the VIX coefficient, so the lowest VIX betas
are bought and the highest sold.

## The book (fixed now)

Round 10's monthly long-short stock-futures book through `futbook.run`: the n highest scores bought and the n lowest
sold in equal rupees from the next close to the next expiry, with round 10's costs, judged beyond the market with the
fit-year beta, frozen.

**Grid:** n = 10 or 20, w = 21 days (the paper's month) or 63 days. 4 settings.

## Data check (before any fit)

The 54 fit periods must have at least 4n scored stocks in at least 90% of periods for n = 10 and w = 21, or the round
stops.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
