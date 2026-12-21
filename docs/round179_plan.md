# Round 179 plan: daytime reversal

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Lou, Polk and Skouras (2019, Journal of Financial Economics, "A tug of war: Overnight versus intraday expected
returns") split each day's return into its overnight part (previous close to open) and its daytime part (open to
close). Different clienteles trade in the two sessions, and a share's past daytime returns predict its future returns
with the opposite sign to its past overnight returns: shares that rose most during the day over the past month do
worse, those that fell most during the day do better. Round 28 tested the overnight part and round 131 the sign
pattern of Akbas and others; no round has used the daytime part alone. This idea was not chosen from a test-year
result of this project, so it is idea 269, with a real fit.

## The bar (METHOD rule 4)

268 tests so far; round 179 adds 1 idea, so **269 tests**, and the bar is **0.05 / 269 = 0.000186**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

NSE share files (EQ series, 2014 on), each day's open and close per stock-futures symbol. A split changes the open and
close together, so the daytime return needs no adjustment. A signal read at the close of expiry day t uses share-file
days up to and including t and trades at the close of day t + 1 (rule 1).

## The score (fixed now)

For each share-file day with open O and close C both positive, the daytime return ln(C / O). The score is minus the
sum of daytime returns over the last 21 share-file days ending at t, with at least 15 valid days (the sum is scaled
by 21 over the valid days). Higher is bought.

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
