# Round 221 plan: the Nifty calendar spread, each leg at its own at-the-money strike

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 220 meant to sell the near-month at-the-money Nifty straddle and buy the following month's straddle at the same
strike (Eraker and Wu 2017; Johnson 2017), but stopped at its data check: in 42 fit months the following month's call
or put at the near straddle's strike did not trade on the entry day, so only 69.4% of months had all four prices. No
return was computed. This round makes one change before any return is seen: the long straddle uses the following
month's own at-the-money strike (round 7's strike nearest the index with both a call and a put traded on that
expiry). The change comes from round 220's data check, not from any result, so under rule 3 it may be tested on 2021
to 2026. It is idea 311.

## The bar (METHOD rule 4)

310 tests so far; round 221 adds 1 idea, so **311 tests**, and the bar is **0.05 / 311 = 0.000161**, with the
bootstrap and 1.5-times-costs checks.

## The rule

Round 220's rule otherwise unchanged: at the close after each monthly expiry, sell the next monthly at-the-money
straddle, settled at its intrinsic value on expiry day; buy one or half a straddle on the following expiry at that
expiry's own at-the-money strike, sold back at its closes on the close after the near expiry, with round 7's costs on
opening and closing. Returns per rupee of Nifty notional, judged beyond the market with the fit beta against Nifty
futures from entry to the next entry day; a month is skipped when any of the four prices is missing. **Grid:** long
leg of one or half a straddle. 2 settings.

## Data check (before any fit)

At least 90% of fit months must have all four prices.

## Fit and test

- Fit on monthly expiries from January 2009 to December 2020. A setting qualifies with a Newey-West t of at least 2,
  more than half the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on expiries from January 2021 to November 2026 and passes only on rule 4.
