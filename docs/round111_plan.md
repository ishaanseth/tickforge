# Round 111 plan: news with regulators and investigators

Written and committed before this rule was run on any years, and before its data was queried, under
[`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Firms named in regulatory and enforcement actions keep losing value after the news: Karpoff, Lee and Martin (2008)
for SEC enforcement, and studies of SEBI orders and of searches by Indian investigators find falls that continue after
the first report. Chan (2003) found that bad news is followed by drift. GDELT names the regulators and investigators in
the same articles as the companies. Round 97 (ideas 183-184) used the tone of all news, round 110 (idea 197) the news
with rating agencies; no round has used news with regulators and investigators. This idea did not come from a result
of this project. It is idea 198.

## The bar (METHOD rule 4)

197 tests so far; round 111 adds 1 idea, so **198 tests**, and the bar is **0.05 / 198 = 0.000253**.

## Data

GDELT's Global Knowledge Graph in Google BigQuery (`gdelt-bq.gdeltv2.gkg_partitioned`; data: the GDELT Project),
January 2015 to December 2026, with round 97's name matching and fixed list of names for 206 F&O symbols. For each
share and UTC publication day: the number of articles naming the company, and the number of those that also name a
regulator or investigator: an organisation whose matched name starts with `securities exchange board`, `sebi`,
`enforcement directorate`, `central bureau investigation`, `serious fraud investigation`, `income tax department`,
`competition commission`, `reserve bank` or `national company law`. The query is
`python scripts/round3/gdeltbq.py enforce FROM TO`; its result is saved as `data/gdelt111/enforce.tsv`.

## The score (fixed now)

At each monthly expiry day t, over the 30 whole UTC days before day t: A = the share's articles, E = those naming a
regulator or investigator. A share is scored with A of at least 5. The score is −E / A, plus 0.0001 times log(A) so
that among shares with the same share of such news, the more widely covered rank higher. Buy the highest scores, sell
the lowest.

**The book:** round 10's monthly long-short stock-futures book, entry at the close after the expiry, beyond the
market. Grid: 10 or 20 shares a side, 2 settings.

## Data check, fit and test

At least 4 times N scored shares in every fit month, with no more than 10% of months short (else that N is dropped);
fit on monthly stock expiries July 2016 to December 2020 with the usual qualifying rule; a frozen rule runs once on
January 2021 to November 2026 and passes only on rule 4.
