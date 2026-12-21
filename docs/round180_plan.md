# Round 180 plan: timing the Nifty with its overnight returns

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Aboody, Even-Tov, Lehavy and Trueman (2018, Journal of Financial and Quantitative Analysis, "Overnight Returns and
Firm-Specific Investor Sentiment") found that returns from the close to the next open capture the mood of individual
investors, who place orders outside market hours, and that high overnight returns are followed by low returns.
Applied to the whole market, a month in which the Nifty gained much of its return overnight is a month of strong retail
optimism, which should be followed by weaker returns. Round 28 used single shares' overnight moves and round 5 tested
holding the Nifty only overnight or only during the day; no round has timed the index with its own overnight returns.
This idea was not chosen from a test-year result of this project, so it is idea 270, with a real fit.

## The bar (METHOD rule 4)

269 tests so far; round 180 adds 1 idea, so **270 tests**, and the bar is **0.05 / 270 = 0.000185**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 5's daily Nifty opens and closes from Yahoo Finance, and round 138's daily Nifty futures book with roll costs.
Before 2011 Yahoo's Nifty opens move much less than later ones (a daily standard deviation of the overnight return of
about 0.2% in 2009 and 2010 against about 0.5% from 2011), so they are not used: readings start in January 2011. The
reading for a month is taken at its last Nifty trading day and traded at the next close (rule 1).

## The signal (fixed now)

For each calendar month from January 2011: the sum over its trading days of ln(open / previous day's close) (at least
15 days, otherwise no reading). **Up** when the month's sum is below the median of all earlier months' sums (at least
24 of them), **down** when at or above.

## The book (fixed now)

Long the Nifty future while up; when down, flat or short. Judged beyond the market with the fit-year beta, frozen.

**Grid:** down means flat, or short. 2 settings.

## Data check (before any fit)

At least 90% of fit months must have a reading, or the round stops.

## Fit and test

- Fit on January 2013 to December 2020 (the first 24 months of readings set up the median). A setting qualifies with
  a Newey-West t of at least 2, more than half the calendar years up and at most 10% of months without a reading; the
  best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
