# Round 193 plan: timing the Nifty with fear abroad (the US VIX)

Written and committed before this rule was run on any years, and before the data was downloaded, under
[`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Money flows into emerging markets in step with global risk appetite, which the US VIX measures (Rey 2013, the
"global financial cycle"; Bekaert, Hoerova and Lo Duca 2013 on the VIX as risk aversion). When fear abroad is high,
emerging-market shares are cheap relative to their risk and later returns are higher, as a risk premium paid for
holding them through the fright. Round 5 timed the Nifty with India VIX and round 150 used each share's sensitivity
to India VIX; round 86 used oil and the dollar, round 95 US Treasury yields. No round has used the US VIX. This idea
was not chosen from a test-year result of this project, so it is idea 283, with a real fit.

## The bar (METHOD rule 4)

282 tests so far; round 193 adds 1 idea, so **283 tests**, and the bar is **0.05 / 283 = 0.000177**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- The CBOE VIX's daily closes from Yahoo's chart service (`^VIX`), 2007 on, saved under `data/vix193/` (kept out of
  the repo) with its md5.
- The US session dated d closes after NSE's close on day d. At the last NSE trading day of each month (day t), the
  reading is the VIX close of the latest US session dated before day t, so it is known by NSE's close on day t; it is
  traded at the close of day t + 1 (rule 1).
- Round 175's daily Nifty futures book with round 138's roll costs, judged beyond the market with the fit-year beta,
  frozen.

## The signal (fixed now)

The month is **fearful** when its reading is above the median of the previous 24 monthly readings (at least 20 of
them), **calm** otherwise. Long the Nifty future while fearful; while calm, flat or short.

**Grid:** calm = flat or short. 2 settings.

## Data check (before any fit)

At least 90% of fit months must have a reading, or the round stops.

## Fit and test

- Fit on January 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of months without a reading; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
