# Round 165 plan: timing the Nifty with policy uncertainty in the news

Written and committed before this rule was run on any years, and before its data was pulled, under
[`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Baker, Bloom and Davis (2016) measure economic policy uncertainty (EPU) by the share of news articles about the
economy, policy and uncertainty together. Brogaard and Detzel (2015, Management Science, "The Asset-Pricing
Implications of Government Economic Policy Uncertainty") found that high EPU forecasts higher US market returns over
the following months: investors demand a premium for bearing policy risk. GDELT's Global Knowledge Graph tags
articles with Baker, Bloom and Davis's word lists (themes EPU_ECONOMY, EPU_POLICY, EPU_UNCERTAINTY and their
variants) and with the places they mention. Round 94 timed the Nifty with the tone and conflict of news events about
India; no round has used policy uncertainty. This idea was not chosen from a test-year result of this project, so it
is idea 255, with a real fit.

## The bar (METHOD rule 4)

254 tests so far; round 165 adds 1 idea, so **255 tests**, and the bar is **0.05 / 255 = 0.000196**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- GDELT's Global Knowledge Graph in Google BigQuery (`gdelt-bq.gdeltv2.gkg_partitioned`), 18 February 2015 to
  30 November 2026: for each day, the articles whose locations include India (country code IN), and how many of them
  carry an EPU economy theme, an EPU policy theme and an EPU uncertainty theme all together. A dry run put the scan
  at about 2.6 TB, about $16, within the project's BigQuery cap. Data: the GDELT Project.
- Round 138's daily Nifty futures book with roll costs. The reading for a month is taken at its last Nifty trading
  day from articles dated up to that day (GDELT dates by publication in UTC, which ends 5 hours 30 minutes after
  India's close, so the last UTC day is left out: the month's reading uses days up to the day before) and traded at
  the next close (rule 1).

## The signal (fixed now)

Each month's EPU share = the month's India articles with all three EPU themes over all its India articles (at least
10,000 India articles, otherwise no reading), using UTC days from the first of the month to the day before its last
Nifty trading day. **Up** when the month's share is above the median of all earlier months' (at least 12 of them),
**down** when at or below.

## The book (fixed now)

Long the Nifty future while up; when down, flat or short. Judged beyond the market with the fit-year beta, frozen.

**Grid:** down means flat, or short. 2 settings.

## Data check (before any fit)

At least 90% of fit months must have a reading, or the round stops.

## Fit and test

- Fit on March 2016 to December 2020 (the first 12 months of readings set up the median). A setting qualifies with a
  Newey-West t of at least 2, more than half the calendar years up and at most 10% of months without a reading; the
  best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.

## Amendment before any run (after the data pull, before any reading was compared with returns)

The pulled counts show that GDELT tagged no article with an EPU theme before December 2015 (zero in every month from
February to November 2015, and December 2015 only partly tagged). So:

- months before January 2016 give **no reading** (they would read as zero uncertainty);
- with 12 earlier months needed for the median, the first reading is for January 2017, so the **fit runs from January
  2017 to December 2020** instead of March 2016.

Nothing else changes. The counts were looked at only month by month for coverage; no reading was set against Nifty
returns before this amendment was committed.
