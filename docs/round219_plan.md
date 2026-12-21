# Round 219 plan: the skew premium in Nifty options

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Index puts out of the money cost more, in implied volatility, than calls the same distance out, and Kozhan, Neuberger
and Schneider (2013, *The Skew Risk Premium in the Equity Index Market*) found that selling that skew (selling
out-of-the-money puts and buying out-of-the-money calls, with the market risk taken out) has earned a premium in the
S&P 500. Round 7 sold straddles, strangles, condors and puts on the Nifty, and round 85 used the skew as a sign for
the index; a risk reversal that sells the put wing and buys the call wing has not been tested here. The idea comes from
that paper, not from any test-year result of this project, so it is idea 309, with a real fit.

## The bar (METHOD rule 4)

308 tests so far; round 219 adds 1 idea, so **309 tests**, and the bar is **0.05 / 309 = 0.000162**, with the
bootstrap and 1.5-times-costs checks.

## The rule

Round 7's machinery: NSE's own Nifty option closes on the day after each monthly expiry (round 7's files), its costs
(STT, exchange and SEBI fees, stamp duty, brokerage with GST, and slippage of 1% of the premium, at least Rs 0.50, on
every leg) and its settlement against the Nifty's close on expiry day. At the close after each monthly expiry, sell the
next monthly put whose strike is nearest the Nifty times (1 − x) and buy the call nearest the Nifty times (1 + x), held
to expiry. Returns are per rupee of Nifty notional, judged beyond the market with the fit-year beta against Nifty
futures over the same span (round 7's market series), which takes out the position's lean on the index.
**Grid:** x = 3% or 5%. 2 settings.

## Data check (before any fit)

At least 90% of fit months must have both legs priced.

## Fit and test

- Fit on monthly expiries from January 2009 to December 2020. A setting qualifies with a Newey-West t of at least 2,
  more than half the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on expiries from January 2021 to November 2026 and passes only on rule 4.
