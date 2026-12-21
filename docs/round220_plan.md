# Round 220 plan: selling the front of the Nifty volatility curve

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

The premium investors pay for index options is largest in the shortest maturities: short-dated variance is dearer,
against what is later realised, than longer-dated variance (Eraker and Wu 2017, *Explaining the Negative Returns to
Volatility Claims*; Johnson 2017, *Risk Premia and the VIX Term Structure*), so a calendar spread that sells
near-month options and buys later ones collects that difference with less exposure to a jump in volatility than a
plain short straddle. Round 7 sold straddles on one maturity and round 85 used the term structure as a sign for the
index; a calendar spread has not been tested here. The idea comes from that literature, not from any test-year result
of this project, so it is idea 310, with a real fit.

## The bar (METHOD rule 4)

309 tests so far; round 220 adds 1 idea, so **310 tests**, and the bar is **0.05 / 310 = 0.000161**, with the
bootstrap and 1.5-times-costs checks.

## The rule

Round 7's files, costs and settlement. At the close after each monthly expiry (entry day e), sell the next monthly
at-the-money straddle (round 7's strike nearest the index with both a call and a put) and buy the straddle at the same
strike on the following monthly expiry. The short straddle is settled at its intrinsic value on its expiry day; the
long straddle is sold back at its closes on the next entry day (the close after that expiry), paying round 7's costs
on each leg when it is opened and when it is closed (with STT on the sale). Returns are per rupee of Nifty notional,
judged beyond the market with the fit beta against Nifty futures from e to the next entry day. A month is skipped when
any of the four prices is missing. **Grid:** the long leg held as one straddle, or as half a straddle (the spread
weighted toward the short side). 2 settings.

## Data check (before any fit)

At least 90% of fit months must have all four prices.

## Fit and test

- Fit on monthly expiries from January 2009 to December 2020. A setting qualifies with a Newey-West t of at least 2,
  more than half the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on expiries from January 2021 to November 2026 and passes only on rule 4.
