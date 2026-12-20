# Round 110 plan: credit-rating news

Written and committed before this rule was run on any years, and before its data was queried, under
[`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Dichev and Piotroski (2001) and Jorion and Zhang (2007) found that share prices keep falling for months after a credit
rating downgrade, while upgrades carry little news; studies of Indian ratings by CRISIL and ICRA find similar price
reactions to downgrades. NSE's and the agencies' own records of rating actions are not open to this project, but news
of them is: GDELT names the companies and the rating agencies in the same article, with the article's tone. Round 97
(ideas 183-184) used the tone of all news naming a company; no round has used rating news. This idea did not come from
a result of this project. It is idea 197.

## The bar (METHOD rule 4)

196 tests so far; round 110 adds 1 idea, so **197 tests**, and the bar is **0.05 / 197 = 0.000254**.

## Data

GDELT's Global Knowledge Graph in Google BigQuery (`gdelt-bq.gdeltv2.gkg_partitioned`; data: the GDELT Project),
January 2015 to December 2026, read with round 97's name matching and fixed list of names for 206 F&O symbols. An
article counts for a share when its organisations name the company and also a rating agency: an organisation whose
matched name starts with `crisil`, `icra`, `care ratings`, `credit analysis research`, `india ratings`, `fitch`,
`moody` or `standard poor`. For each share and UTC publication day: the number of such articles and their mean tone.
The query is `python scripts/round3/gdeltbq.py ratings FROM TO`; its result is saved as `data/gdelt110/ratings.tsv`.

## The score (fixed now)

At each monthly expiry day t: the share's rating articles on the 30 whole UTC days before day t. A share is scored if
it has at least 1 such article; the score is their mean tone. Buy the highest scores, sell the lowest.

**The book:** round 10's monthly long-short stock-futures book, entry at the close after the expiry, beyond the
market. Grid: 5 or 10 shares a side, 2 settings.

## Data check, fit and test

At least 4 times N scored shares in every fit month, with no more than 10% of months short (else that N is dropped);
fit on monthly stock expiries July 2016 to December 2020 with the usual qualifying rule; a frozen rule runs once on
January 2021 to November 2026 and passes only on rule 4.
