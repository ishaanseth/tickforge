# Round 172 plan: momentum ranked against beta

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Momentum's crashes come from its beta: after a market fall, past winners are low-beta shares and past losers high-
beta ones, so a plain winners-minus-losers book is short the market just when it rebounds (Grundy and Martin 2001;
Daniel and Moskowitz 2016). Grundy and Martin found that hedging momentum's time-varying beta raises its Sharpe ratio
and removes most of its crash risk. Rounds 52, 116 and 130 tested plain momentum on Indian stock futures and none
qualified; rounds 167 and 171 found that ranking a score against beta changes what it earns on 2016 to 2020. This
round ranks 12-1 month momentum against each stock's beta, so the book's winners and losers have the same beta. The
beta step was chosen after rounds 167 and 171's fits, which tested nothing, and momentum from the papers above, not
from any test-year result. It is idea 262, with a real fit.

## The bar (METHOD rule 4)

261 tests so far; round 172 adds 1 idea, so **262 tests**, and the bar is **0.05 / 262 = 0.000191**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 133's split-adjusted share returns matched to stock-futures symbols (round 8's calendar, from 2007, so no
period lacks history) and round 5's Nifty closes. A signal read at the close of expiry day t uses data up to and
including day t and trades at the close of day t + 1 (rule 1).

## The score (fixed now)

- Raw score: the share's compounded return over share-file days t - 251 to t - 21 (the last year less the last
  month), with at least 200 of those 231 days having a return.
- Ranked against beta with `betaneutral.wrap`, as in rounds 167 and 171: the residual of a cross-sectional
  regression of the raw score on 252-day betas with a constant. Higher is bought.

## The book (fixed now)

Round 10's monthly long-short stock-futures book through `futbook.run`, with round 10's costs, judged beyond the
market with the fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Data check (before any fit)

The 54 fit periods must have at least 4n scored stocks in at least 90% of periods for n = 10, or the round stops.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
