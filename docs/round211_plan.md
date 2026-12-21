# Round 211 plan: timing the Nifty with the tone of all quarterly-results news

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 144's
GDELT file for 2016 to 2020, already downloaded; the news for 2021 to 2026 is downloaded only if a setting qualifies on
the fit years.

## Where the idea comes from (METHOD rule 3)

Kothari, Lewellen and Warner (2006, *Stock Returns, Aggregate Earnings Surprises, and Behavioral Finance*) found that
the market does not rise after good aggregate earnings news; if anything it falls, because good earnings come with
rising discount rates. Round 144 used the tone of each company's results news across shares; the market-wide tone, as
a sign for the index, has not been tested here. The idea comes from that paper, not from any test-year result of this
project, so it is idea 301, with a real fit.

## The bar (METHOD rule 4)

300 tests so far; round 211 adds 1 idea, so **301 tests**, and the bar is **0.05 / 301 = 0.000166**, with the
bootstrap and 1.5-times-costs checks.

## The reading

At each month's last NSE trading day t, the article-weighted mean GDELT tone of all quarterly-results articles in
round 144's file (every company in round 97's name map, each symbol's articles counted as listed) on whole UTC days 1
to 90 before t, which covers one results season; at least 100 articles are needed. The month reads as **good news**
when that tone is above the median of the previous 12 monthly readings (at least 10 needed).

## The rule

Following the paper, long the Nifty near future after months of weaker results news; after good-news months, flat or
short. Traded at the next close (METHOD rule 1), with round 138's Nifty futures book and costs, beyond the market
with the fit beta. **Grid:** after good news, flat or short. 2 settings.

## Data check (before any fit)

At least 90% of fit months must have a reading.

## Fit and test

- Fit on July 2017 to December 2020 (the file starts in March 2016, so the first readings with 12 months of history
  come in mid-2017). A setting qualifies with a Newey-West t of at least 2, more than half the calendar years up and
  at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4, with round 144's query
  rerun for those years.

## Cost of the data

None for the fit. Round 144's query for 2021 to November 2026 scans about 0.25 TB (about $1.50), dry-run and logged
before it runs, and only if a setting qualifies.
