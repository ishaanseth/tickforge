# Round 225 plan: buying stock futures in the month their results are due

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The fit uses round
144's results news for 2016 to 2020, already in `data/gdelt144/`; it has not been used for this rule. News for 2021
to 2026 is downloaded only if a setting qualifies on the fit years.

## Where the idea comes from (METHOD rule 3)

Beaver (1968) found that prices move more around earnings announcements, and Frazzini and Lamont (2007, *The Earnings
Announcement Premium and Trading Volume*) found that US shares earn more in the months they are expected to report,
with the month predicted from the report a year earlier. Barber, De George, Lehavy and Trueman (2013, *The earnings
announcement premium around the globe*) found the same premium in most of 20 countries. Indian companies report every
quarter on a regular calendar, so the month a result is due is easy to predict from GDELT's results news a year or a
quarter earlier. This project has tested the tone of results news (rounds 144 and 211) and the drift after results
(round 145), but not the premium for holding a share into its results. The idea comes from that literature, not from
any test-year result of this project, so it is idea 315, with a real fit.

## The bar (METHOD rule 4)

314 tests so far; round 225 adds 1 idea, so **315 tests**, and the bar is **0.05 / 315 = 0.000159**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- Round 144's per-share, per-UTC-day counts of GDELT articles whose web address reads as quarterly-results news
  (round 97's name map). GDELT asks to be credited; its data is free to use.
- A share's **results day** in a calendar quarter is its day with the most such articles in that quarter, the
  earliest on a tie, counted only if that day has 2 or more articles.
- A results day d **predicts** a result at d + L days, with L = 364 (a year later) or L = 91 (a quarter later).
  Every prediction uses news at least 91 days old at the time of the trade, so it was known (rule 2).

## The book (fixed now)

Round 10's monthly periods: at each monthly expiry, buy in equal rupees the stock futures of every share with a
predicted result after the next day's close and on or before the next expiry, from the next close to the next expiry
(rule 1), with round 10's returns and `side_cost10` once per period. With fewer than 3 such shares the period holds
nothing and earns zero; it is not counted as skipped, because results come in seasons and some months have few.
Judged beyond the market with the fit-year beta, frozen.

**Grid:** L = 364 or 91 days. 2 settings.

## Data check (before any fit)

For each setting, at least 60% of fit periods must hold 3 or more shares; a setting that fails is not fitted, and if
both fail the round stops.

## Fit and test

- Fit on expiries April 2017 to December 2020 (the year setting needs a year of news first; both use the same months).
  A setting qualifies with a Newey-West t of at least 2 and more than half the calendar years up; the best fit Sharpe
  is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.

## Cost of the data

Nothing for the fit. If a setting qualifies, results news for December 2020 to November 2026 is pulled once from
BigQuery, dry-run and logged first, at about $1 to $2.
