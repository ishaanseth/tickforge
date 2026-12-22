# Round 244 plan: buying stock futures after news of a demerger

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The news for 2015 to
2020 is downloaded from GDELT after this plan is committed; the news for 2021 to 2026 only if a setting qualifies.

## Where the idea comes from (METHOD rule 3)

Cusatis, Miles and Woolridge (1993, *Restructuring through spinoffs*) found that US parent companies, and the units
they spun off, beat comparable firms for up to three years after a spinoff, and McConnell and Ovtchinnikov (2004)
found the same over a longer sample. Indian companies often announce demergers (hiving a business off into a new
listed company). Rounds 210, 218, 241, 242 and 243 tested other company events in GDELT news (equity raising, new
plants, dividend increases and acquisitions); demergers have not been tested. The idea comes from that literature,
not from any test-year result of this project, so it is idea 334, with a real fit.

## The bar (METHOD rule 4)

333 tests so far; round 244 adds 1 idea, so **334 tests**, and the bar is **0.05 / 334 = 0.000150**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- GDELT's Global Knowledge Graph (version 2) in Google BigQuery, with round 97's name map, as in rounds 241 to 243.
  GDELT asks to be credited; its data is free to use.
- An article counts as **a demerger** when its lower-cased web address, read as words, has one of demerger,
  demergers, demerge, demerges, demerged, demerging, spinoff, spinoffs, hive, hives, hiving; and none of sebi,
  penalty, probe, denies, deny, rumour, rumours, rumor, calls, call, scraps, scrapped, drops, dropped, shelves,
  shelved. Only the parent's own futures trade: the new company has no futures until it is added to F&O, and the
  name map only covers F&O companies.
- Articles are dated by GDELT's UTC publication day; the signal read at the close of expiry day t uses whole UTC days
  1 to W before t and trades at the close of day t + 1 (rule 1). BigQuery returns, for each fit expiry, each share
  with an article on UTC days 1 to 365 before it and the age of the latest.
- On a demerger's record day the parent's price falls by the value moved to the new company. Round 10's returns
  replace a future's day move that is far from its share's with the share's, and how well that handles a demerger is
  not checked. So the report lists every held share whose period return is below −25%, so that a demerger booked as
  a loss can be seen; this is a description and changes nothing in the rule.

## The book (fixed now)

Round 120's event book on round 10's context: at each monthly expiry, the shares with at least one demerger article
in the last W days are bought in equal rupees from the next close to the next expiry, with round 10's returns and
`side_cost10` once per period; with fewer than 3 such shares the period is flat. Judged beyond the market with the
fit-year beta, frozen.

**Grid:** W = 180 or 365 days. 2 settings.

## Data check (before any fit)

At least 90% of fit periods must have 3 or more shares for W = 365, or the round stops; W = 180 is fitted only if it
meets the same test.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.

## Cost of the data

About 0.2 TB for the fit years (about $1.20), dry-run and logged first; about as much again for the test years.
