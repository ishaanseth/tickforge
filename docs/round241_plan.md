# Round 241 plan: buying stock futures after news of a dividend increase

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The news for 2016 to
2020 is downloaded from GDELT after this plan is committed and before any return is looked at; the news for 2021 to
2026 is downloaded only if a setting qualifies on the fit years.

## Where the idea comes from (METHOD rule 3)

Michaely, Thaler and Womack (1995, *Price Reactions to Dividend Initiations and Omissions: Overreaction or Drift?*)
found that prices keep rising for a year after a firm starts paying dividends, and later work found drift after
dividend increases too (Benartzi, Michaely and Thaler 1997 on increases; Grullon, Michaely and Swaminathan 2002). An
increase signals that managers expect lasting earnings. Round 108 ranked shares by Yahoo's dividend growth over a year
and round 120 tested buybacks; news of a dividend increase as an event has not been tested. The idea comes from that
literature, not from any test-year result of this project, so it is idea 331, with a real fit.

## The bar (METHOD rule 4)

330 tests so far; round 241 adds 1 idea, so **331 tests**, and the bar is **0.05 / 331 = 0.000151**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- GDELT's Global Knowledge Graph (version 2) in Google BigQuery, with round 97's name map, as in rounds 210, 217 and
  218. GDELT asks to be credited; its data is free to use.
- An article counts as **a dividend increase** when its lower-cased web address, read as words, has dividend or
  dividends together with one of hike, hikes, hiked, raise, raises, raised, increase, increases, increased, special,
  bumper, highest, doubles, record; and none of cut, cuts, slash, slashes, skip, skips, omit, tax, ddt, sebi, court.
- Articles are dated by GDELT's UTC publication day; a signal read at the close of expiry day t uses whole UTC days 1
  to W before day t and trades at the close of day t + 1 (rule 1). As in round 218, BigQuery returns for each fit
  expiry only the shares flagged and the age of the latest article, to keep the result small.

## The book (fixed now)

Round 120's event book on round 10's context: at each monthly expiry, the shares with at least one dividend-increase
article in the last W days are bought in equal rupees from the next close to the next expiry, with round 10's returns
and `side_cost10` once per period; with fewer than 3 such shares the period is flat. Judged beyond the market with the
fit-year beta, frozen.

**Grid:** W = 60 or 120 days (the drift is said to last months, and dividends are announced mostly in results season).
2 settings.

## Data check (before any fit)

At least 90% of fit periods must have 3 or more shares for W = 120, or the round stops; W = 60 is fitted only if it
meets the same test.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.

## Cost of the data

About 0.2 TB for the fit years (about $1.10), dry-run and logged before it runs; about as much again for the test
years.
