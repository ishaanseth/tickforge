# Round 245 plan: selling stock futures after news of a default or insolvency

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The news for 2015 to
2020 is downloaded from GDELT after this plan is committed; the news for 2021 to 2026 only if a setting qualifies.

## Where the idea comes from (METHOD rule 3)

Campbell, Hilscher and Szilagyi (2008, *In search of distress risk*) found that US shares of firms near failure earn
low returns for months afterwards, and Dawkins, Bhattacharya and Bamber (2007) found shares keep falling after
bankruptcy filings. Many Indian F&O companies went through debt defaults and insolvency cases under the 2016
Insolvency and Bankruptcy Code in 2017 to 2020. Round 110 used credit-rating agencies named in the news and round 198
regulator and investigator news; neither used news of defaults or insolvency itself. The idea comes from that
literature, not from any test-year result of this project, so it is idea 335, with a real fit.

## The bar (METHOD rule 4)

334 tests so far; round 245 adds 1 idea, so **335 tests**, and the bar is **0.05 / 335 = 0.000149**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- GDELT's Global Knowledge Graph (version 2) in Google BigQuery, with round 97's name map, as in rounds 241 to 244.
  GDELT asks to be credited; its data is free to use.
- An article counts as **a default or insolvency** when its lower-cased web address, read as words, has one of
  default, defaults, defaulted, defaulter, defaulters, insolvency, bankruptcy, bankrupt, nclt, ibc; and none of
  denies, deny, rumour, rumours, rumor, avert, averts, averted, avoid, avoids, avoided, no, not, settles, settled,
  clears, cleared. A company named in such an article may be the debtor, a lender or a bidder for the debtor's assets;
  the rule does not try to tell them apart, so banks owed money are flagged too.
- Articles are dated by GDELT's UTC publication day; the signal read at the close of expiry day t uses whole UTC days
  1 to W before t and trades at the close of day t + 1 (rule 1). BigQuery returns, for each fit expiry, each share
  with an article on UTC days 1 to 365 before it and the age of the latest.

## The book (fixed now)

Round 120's event book on round 10's context: at each monthly expiry, the shares with at least one default or
insolvency article in the last W days are sold in equal rupees from the next close to the next expiry, with round 10's
returns and `side_cost10` once per period; with fewer than 3 such shares the period is flat. Judged beyond the market with the
fit-year beta, frozen.

**Grid:** W = 90 or 365 days. 2 settings.

## Data check (before any fit)

At least 90% of fit periods must have 3 or more shares for W = 365, or the round stops; W = 90 is fitted only if it
meets the same test.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.

## Cost of the data

About 0.2 TB for the fit years (about $1.20), dry-run and logged first; about as much again for the test years.
