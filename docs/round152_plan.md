# Round 152 plan: timing the Nifty with return dispersion

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Maio (2016, Journal of Banking and Finance, "Cross-sectional return dispersion and the equity premium") found that
the spread of individual stock returns around the market in a month predicts the next month's US market return with
a negative sign: high dispersion goes with higher risk and economic stress ahead, and lower returns, and a market
timing rule built on it beat buying and holding. Round 138 timed the Nifty with the left tail of share returns and
round 141's family used option activity; no round has used the cross-sectional dispersion of returns. This idea was
not chosen from a test-year result of this project, so it is idea 242, with a real fit.

## The bar (METHOD rule 4)

241 tests so far; round 152 adds 1 idea, so **242 tests**, and the bar is **0.05 / 242 = 0.000207**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 8's split-adjusted panel of NSE share returns (2007 on) and round 138's daily Nifty futures book with roll
costs. The reading for a month is taken at its last share-file close and traded at the next close (rule 1).

## The signal (fixed now)

For each calendar month, take every share with at least 15 days of returns in the month, every daily move under 50%
in size, and median daily rupees traded of at least 10 lakh; compound its daily returns into the month's return.
Dispersion is the cross-sectional standard deviation of those returns (at least 500 shares, otherwise no reading).
**Up** when the month's dispersion is below the median of all earlier months' (at least 24 of them), **down** when
above.

## The book (fixed now)

Long the Nifty future while up; when down, flat or short. Judged beyond the market with the fit-year beta, frozen.

**Grid:** down means flat, or short. 2 settings.

## Data check (before any fit)

At least 90% of fit months must have a reading, or the round stops.

## Fit and test

- Fit on January 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of months without a reading; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
