# Round 195 plan: the Supertrend rule on Nifty futures

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Supertrend, a trailing line set a multiple of the average true range below (or above) the day's midpoint, is one of
the most used trend rules among Indian retail traders and is built into every Indian broker's charting tool; its
common setting is a 10-day range with a multiple of 3. Like round 10's open-interest build-up and put-call ratio, it
is a practitioners' rule with no academic support, tried here as such. Round 5 tested moving-average and time-series
momentum rules on the Nifty, which use closes only; Supertrend uses the day's high and low and flips on a break of
the trailing line. This idea was not chosen from a test-year result of this project, so it is idea 285, with a real
fit.

## The bar (METHOD rule 4)

284 tests so far; round 195 adds 1 idea, so **285 tests**, and the bar is **0.05 / 285 = 0.000175**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

The Nifty 50's daily high, low and close from round 5's Yahoo file (`data/india/nifty.json`); days whose high is
missing, below the low or equal to it are skipped by the rule (the line and trend carry over). The trend at day t's
close is traded at the close of day t + 1 (rule 1), in round 175's daily Nifty futures book with round 138's roll
costs, judged beyond the market with the fit-year beta, frozen.

## The rule (fixed now)

Wilder's average true range over 10 days (ATR). Basic bands: (high + low) / 2 ± 3 × ATR. The final upper band falls
with the basic band and rises only when the previous close was above it; the final lower band rises with the basic
band and falls only when the previous close was below it. The trend turns up when the close crosses above the final
upper band and down when it crosses below the final lower band. Long the Nifty future while the trend is up; while
down, flat or short.

**Grid:** down = flat or short. 2 settings.

## Data check (before any fit)

At least 95% of fit days must have a trend reading, or the round stops.

## Fit and test

- Fit on January 2008 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of months without a reading; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
