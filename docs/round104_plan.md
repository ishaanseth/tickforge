# Round 104 plan: shares linked in the news

Written and committed before this rule was run on any years, and before its data was queried, under
[`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Scherbina and Schlusche (2015, "Economic linkages inferred from news stories and the predictability of stock
returns") linked US firms that were named in the same news stories and found that a firm's return follows its linked
firms' past returns: news about one reaches the price of the other slowly. Cohen and Frazzini (2008) found the same for
customers and suppliers. Round 25 (idea 89) used statistical companions, the shares whose returns had moved most like
a share's, and bet on catch-up; round 101 (idea 188) used business groups. No round has used links drawn from the
news. This idea did not come from a result of this project. It is idea 191.

## The bar (METHOD rule 4)

190 tests so far; round 104 adds 1 idea, so **191 tests**, and the bar is **0.05 / 191 = 0.000262**.

## Data

GDELT's Global Knowledge Graph in Google BigQuery (`gdelt-bq.gdeltv2.gkg_partitioned`; data: the GDELT Project),
January 2015 to December 2026, read with round 97's name matching and round 97's fixed list of names for 206 F&O
symbols (`results/round97/name_map.json`). For each pair of symbols and each calendar month (UTC publication date),
the number of distinct articles that name both. The query is in `scripts/round3/gdeltbq.py`; its result is saved as
`data/gdelt104/pairs.tsv`.

## The score (fixed now)

At each monthly expiry day t:

- **Links:** for each pair, the articles naming both in the 12 whole calendar months before the month of day t. A pair
  is linked with at least 3 such articles; its weight is that count.
- **Score:** the link-weighted mean, over a share's linked shares, of their excess returns over the 20 trading days up
  to day t (the share return less round 10's market return, as round 99 measures it, needing 15 of the 20 days). A
  share needs at least 2 linked shares with a return. Buy the highest scores and sell the lowest.

**The book:** round 10's monthly long-short stock-futures book, entry at the close after the expiry, beyond the
market. Grid: 10 or 20 shares a side, 2 settings.

## Data check, fit and test

At least 4 times N scored shares in every fit month, with no more than 10% of months short (else that N is dropped);
fit on monthly stock expiries July 2016 to December 2020 with the usual qualifying rule; a frozen rule runs once on
January 2021 to November 2026 and passes only on rule 4.
