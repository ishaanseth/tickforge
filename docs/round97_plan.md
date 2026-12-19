# Round 97 plan: company news from GDELT

Written and committed before either rule was run on any years, under [`METHOD.md`](METHOD.md). The news counts and
tone for 2016 to 2020 were downloaded first (to fix how company names are matched and how many shares they cover),
but no returns were looked at with them. The 2021 to 2026 news is not downloaded yet; it will be pulled only if a
setting qualifies on the fit years.

## Where the ideas come from (METHOD rule 3)

Tetlock, Saar-Tsechansky and Macskassy (2008) find that the share of negative words in news about a firm predicts its
next earnings and returns, which drift in the same direction for some time: markets take bad news in slowly. Fang and
Peress (2009) find that shares with no media coverage earn more than heavily covered ones, the media's version of
Merton's (1987) investor recognition. Round 94 used the tone of news about India as a whole, not about companies, and
round 96 used Wikipedia page views; the neglect test there (idea 182) failed its fit, but Fang and Peress is an older
and separate result about news coverage, and this rule was written from it, not from round 96's numbers. Neither
idea was chosen from a test-year result of this project, so both are new (ideas 183 and 184), each with a real fit.

## The bar (METHOD rule 4)

182 tests so far; round 97 adds 2 ideas, so **184 tests**, and the bar is **0.05 / 184 = 0.000272**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- GDELT's Global Knowledge Graph (version 2), which reads world online news in many languages and lists the
  organisations each article names and its tone, as copied in Google BigQuery (`gdelt-bq.gdeltv2.gkg_partitioned`).
  GDELT asks to be credited; its data is free to use.
- Names are matched after lower-casing, dropping punctuation and the words the, and, of, ltd, limited, co, company,
  corporation, corp, pvt, inc, india and indian, on both sides; names shorter than 5 letters are dropped. A name that
  is also a common name for a non-Indian organisation or a generic phrase (for example "union bank", "state bank",
  "hotels", "titan") is dropped, before any fit; the list and the map are in
  [`results/round97/name_map.json`](../results/round97/name_map.json). Each article counts once per company.
- Articles are dated by GDELT's UTC publication time. A signal read at the close of expiry day t uses only whole UTC
  days before day t, and trades at the close of day t + 1 (rule 1).
- **The book:** round 10's monthly long-short stock-futures book, as in round 96.

## The two ideas and their grid (fixed now)

- **183, news tone:** the article-weighted average tone over the last 30 days minus the share's article-weighted
  tone over the 180 days before. A share needs at least 5 articles in the 30 days and 10 in the 180. Side: buy the
  biggest rise in tone (drift, as in Tetlock et al.) or the biggest fall (reversal). Grid: side high or low, 10 or 20
  shares a side, 4 settings.
- **184, little news:** minus log(1 + the share's articles over the last 60 days), among shares whose name had at
  least one article in the 365 days before that (so a name GDELT never finds is not taken for neglect). The least
  covered are bought. Grid: 10 or 20 shares a side, 2 settings.

## Data check (before any fit)

Every fit month must have at least 4 times N scored shares that can be held, and no more than 10% of fit months may
fall short; otherwise that N is dropped.

## Fit and test

As in round 96: fit on monthly stock expiries July 2016 to December 2020; a setting qualifies with a Newey-West t of
at least 2, more than half the calendar years up and at most 10% of months skipped; for each idea the best
qualifying fit Sharpe is frozen with its beta; a frozen rule runs once on January 2021 to November 2026 and passes
only on rule 4.

## Cost of the data

The fit years scanned about 0.2 TiB of GDELT in the owner's own Google Cloud project, about $1 at on-demand prices,
each query estimated with a dry run first.

## Amendment before the fit

The first data check counted days from April 2016, so the 180- and 365-day look-backs left the early fit months
short. GDELT's 2015 news (from February, when this version of GDELT begins) was downloaded and days are now counted
from January 2015; no returns had been looked at. With it, every fit month has at least 79 scored shares for idea 183
(one month under 80) and 95 for idea 184, so both N pass the check
([`results/round97/tone/data_check.json`](../results/round97/tone/data_check.json),
[`results/round97/quiet/data_check.json`](../results/round97/quiet/data_check.json)).
