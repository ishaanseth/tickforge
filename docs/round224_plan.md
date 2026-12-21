# Round 224 plan: the skew premium in Bank Nifty options

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 219 sold the next monthly Nifty put about 3% or 5% below the index and bought the call the same distance above,
held to expiry (Kozhan, Neuberger and Schneider 2013). On 2009 to 2020 the 3% version made 2.6% a year beyond the
market before costs (t 2.04, up in 10 of 12 years) but did not qualify after costs (t 1.75). Bank Nifty options are
the most traded index options in India, with a steeper skew; this round runs round 219's rule on them. It was chosen
from round 219's fit, not from any test year, so under rule 3 it may be tested on 2021 to 2026; its fit years lie
inside the years it was chosen from, so the fit is a check, not evidence. It is idea 314.

## The bar (METHOD rule 4)

313 tests so far; round 224 adds 1 idea, so **314 tests**, and the bar is **0.05 / 314 = 0.000159**, with the
bootstrap and 1.5-times-costs checks.

## The rule

Round 219's rule and round 7's costs on Bank Nifty: on round 7's entry days (the close after each Nifty monthly
expiry), from the Bank Nifty options in the same NSE files, sell the next monthly Bank Nifty put whose strike is
nearest the index times (1 − x) and buy the call nearest the index times (1 + x), held to their expiry and settled
against the Bank Nifty's close that day (round 5's Yahoo file, the same index NSE settles against). Returns per rupee
of Bank Nifty notional, judged beyond the market with the fit beta against the Bank Nifty's return over the same span
less round 5's carry. **Grid:** x = 3% or 5%. 2 settings.

## Data check (before any fit)

At least 90% of fit months must have both legs priced and a Bank Nifty close on the expiry day.

## Fit and test

- Fit on monthly expiries from January 2009 to December 2020. A setting qualifies with a Newey-West t of at least 2,
  more than half the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on expiries from January 2021 to November 2026 and passes only on rule 4.
