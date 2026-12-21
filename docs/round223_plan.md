# Round 223 plan: the Nifty skew premium, three months at a time

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 219 sold the next monthly Nifty put about 3% or 5% below the index and bought the call the same distance above,
held to expiry (Kozhan, Neuberger and Schneider 2013). On its fit years, 2009 to 2020, the 3% version made 2.6% a year
beyond the market before costs (Newey-West t 2.04, up in 10 of 12 years) and 2.2% after (t 1.75): two option legs a
month cost enough to keep it from qualifying. This round trades the same skew a quarter at a time, so the legs are
paid four times a year instead of twelve: the third monthly expiry, held to expiry. It was chosen from round 219's
fit, not from any test year, so under rule 3 it may be tested on 2021 to 2026; its fit years lie inside the years it
was chosen from, so the fit is a check, not evidence. It is idea 313.

## The bar (METHOD rule 4)

312 tests so far; round 223 adds 1 idea, so **313 tests**, and the bar is **0.05 / 313 = 0.000160**, with the
bootstrap and 1.5-times-costs checks.

## The rule

Round 219's rule and costs with one change: at the close after every third monthly expiry (those of March, June,
September and December), sell the put nearest the index times (1 − x) and buy the call nearest the index times
(1 + x) on the monthly expiry three months later, held to that expiry. Returns per rupee of Nifty notional, judged
beyond the market with the fit beta against Nifty futures over the same span. **Grid:** x = 3%, 5% or 7% (with three months
to run, one wing further out than round 219's). 3 settings.

## Data check (before any fit)

At least 90% of fit quarters must have both legs priced.

## Fit and test

- Fit on quarters ending March 2009 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than
  half the calendar years up and at most 10% of quarters skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on quarters ending March 2021 to September 2026 and passes only on rule 4.
