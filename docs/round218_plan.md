# Round 218 plan: selling stock futures after news of capacity expansion

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The news for 2016 to
2020 is downloaded from GDELT after this plan is committed and before any return is looked at; the news for 2021 to
2026 is downloaded only if a setting qualifies on the fit years.

## Where the idea comes from (METHOD rule 3)

Titman, Wei and Xie (2004, *Capital Investments and Stock Returns*) found that firms that raise their capital
investment sharply go on to do worse than other firms, most of all where managers have room to overinvest, and later
work on asset growth found the same (Cooper, Gulen and Schill 2008). Indian companies announce new plants and
capacity additions in the news; that news has not been tested here. The idea comes from that literature, not from any
test-year result of this project, so it is idea 308, with a real fit.

## The bar (METHOD rule 4)

307 tests so far; round 218 adds 1 idea, so **308 tests**, and the bar is **0.05 / 308 = 0.000162**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- GDELT's Global Knowledge Graph (version 2) in Google BigQuery, with round 97's name map, as in rounds 210 and 217.
  GDELT asks to be credited; its data is free to use.
- An article counts as **capacity expansion** when its lower-cased web address, read as words, has one of capex;
  capacity with expansion, expand, expands, add, adds, addition or increase; or new with plant, plants, factory,
  facility or unit; and none of sebi, court, penalty, shut, shutdown, closure, fire, strike.
- Articles are dated by GDELT's UTC publication day; a signal read at the close of expiry day t uses whole UTC days 1
  to W before day t and trades at the close of day t + 1 (rule 1).

## The book (fixed now)

Round 120's event book on round 10's context: at each monthly expiry, the shares with at least one capacity-expansion
article in the last W days are sold in equal rupees from the next close to the next expiry, with round 10's returns
and `side_cost10` once per period; with fewer than 3 such shares the period is flat. Judged beyond the market with the
fit-year beta, frozen.

**Grid:** W = 30 or 60 days. 2 settings.

## Data check (before any fit)

At least 90% of fit periods must have 3 or more shares for W = 60, or the round stops; W = 30 is fitted only if it
meets the same test.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.

## Cost of the data

About 0.2 TB for the fit years (about $1.10), dry-run and logged before it runs; about as much again for the test
years.
