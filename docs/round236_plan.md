# Round 236 plan: midcaps against the Nifty after fear

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Small and mid-sized shares fall harder than large ones when fear rises and liquidity dries up, and the extra fall is
partly paid back once it passes: the size premium is larger after periods of high market volatility and after market
declines (one strand of Asness and others' 2018 *Size matters, if you control your junk*, and the liquidity-provision
work of Nagel 2012). India VIX measures fear in Indian options. Round 6 tested the Nifty Midcap 50 with momentum and
always-on rules, and round 32 timed the Nifty with India VIX; midcaps against the Nifty after high India VIX have not
been tested. The idea is this project's own reasoning from that literature, so it is idea 326, with a real fit.

## The bar (METHOD rule 4)

325 tests so far; round 236 adds 1 idea, so **326 tests**, and the bar is **0.05 / 326 = 0.000153**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- Round 5's India VIX close at each month's last NSE trading day t, and round 6's Nifty Midcap 50 index and hedged
  book.

## The rule (fixed now)

From the close after t, hold the Nifty Midcap 50 basket against a Nifty futures short of the same value while India
VIX at t is above a level, and nothing otherwise, until the next month-end; round 6's costs. Judged beyond the Nifty
with the fit-year beta, frozen.

**Grid:** the level is the median or the 75th percentile of India VIX's month-end closes over the previous 24 months
(at least 20 needed). 2 settings.

## Data check (before any fit)

At least 90% of fit months must have a reading, or the round stops.

## Fit and test

- Fit on January 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.

## Cost of the data

Nothing: rounds 5 and 6's Yahoo files.
