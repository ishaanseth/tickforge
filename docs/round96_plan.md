# Round 96 plan: attention on Wikipedia

Written and committed before either rule was run on any years, under [`METHOD.md`](METHOD.md). The page-view counts
for April 2016 to December 2020 were downloaded first (to check which articles exist and how many shares they cover),
but no returns were looked at with them. The counts for 2021 to 2026 are not downloaded yet; they will be pulled only
if a setting qualifies on the fit years, or for a paper record.

## Where the ideas come from (METHOD rule 3)

How many people look a company up is a direct measure of investor attention. Da, Engelberg and Gao (2011) find that a
jump in Google searches for a stock's name is followed by higher returns over the next few weeks and a reversal
within the year, as attention-driven buyers push prices up; Bank, Larch and Peter (2011) find the same in Germany,
and Moat et al. (2013) use Wikipedia page views for the same purpose. Merton's (1987) investor recognition idea points
the other way for the level of attention: shares few people know about must pay more to be held. Indian F&O shares
have a large retail following, which is where attention effects are usually strongest. No round has used any measure
of attention; round 94 measured the tone of world news about India as a whole, not about single companies. Neither
idea was chosen from a result of this project, so both are new (ideas 181 and 182), each with a real fit.

## The bar (METHOD rule 4)

180 tests so far; round 96 adds 2 ideas, so **182 tests**, and the bar is **0.05 / 182 = 0.000275**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- Daily page views of each company's English Wikipedia article, desktop and mobile web together, from Wikimedia's
  hourly page-view dumps (CC0) as copied in Google BigQuery's public dataset `bigquery-public-data.wikipedia`. Each
  F&O share is matched to its article, its earlier names and the redirects most often used for it (for example
  `Tata_Motors` and `Tata_Motors_Limited`), all listed in
  [`results/round96/title_map.json`](../results/round96/title_map.json); a share's attention is the sum over its titles.
  Article titles came from the company names, not from any returns. Shares with no article found are left out of the
  book that month; in the fit years about 83% of F&O shares have one.
- A day with no row for a title had no views. The dumps count by UTC hour, so a signal read at the close of expiry
  day t uses only whole UTC days before day t (they end at 05:30 IST on day t), and trades at the close of day t + 1
  (rule 1).
- **The book:** round 10's monthly long-short stock-futures book, signal at each monthly expiry, entry at the next
  close, out at the next expiry, beyond the market as round 10 measures it.

## The two ideas and their grid (fixed now)

- **181, attention shock:** log(1 + mean daily views over the last 7 days) minus log(1 + median daily views over the
  56 days before those). Shares whose baseline averages under 5 views a day get no score. Side: buy the biggest
  shocks (attention pushes prices up, as in Da et al.) or the smallest (the push reverses within the month). Grid: side
  high or low, 10 or 20 shares a side, 4 settings.
- **182, neglected shares:** minus log(1 + mean daily views over the last 60 days); the least looked-up shares are
  bought. Shares with fewer than 30 days of views in the window get no score. Grid: 10 or 20 shares a side, 2
  settings.

## Data check (before any fit)

Every fit month must have at least 4 times N scored shares that can be held, and no more than 10% of fit months may
fall short; otherwise that N is dropped.

## Fit and test

- Fit on monthly stock expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2,
  more than half the calendar years up and at most 10% of months skipped; for each idea the best qualifying fit Sharpe
  is frozen with its beta. Before costs on the fit years: a description only.
- A frozen rule runs once on January 2021 to November 2026 and passes only on rule 4. If nothing qualifies, nothing
  is tested and the 2021 to 2026 page views are not downloaded.

## Cost of the data

The page views were queried in the owner's own Google Cloud project. Every query was estimated with a dry run first,
and the bytes billed are logged; the fit years scanned about 3.4 TiB, roughly $21 at on-demand prices.
