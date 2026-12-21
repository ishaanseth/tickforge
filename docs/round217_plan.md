# Round 217 plan: selling stock futures after news of a top officer or director leaving

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The news for 2016 to
2020 is downloaded from GDELT after this plan is committed and before any return is looked at; the news for 2021 to
2026 is downloaded only if a setting qualifies on the fit years.

## Where the idea comes from (METHOD rule 3)

Sudden departures of chief executives and finance chiefs are followed by falling prices (Warner, Watts and Wruck 1988;
Denis and Denis 1995), and in India several exits of independent directors and auditors came before trouble with a
company's accounts, which led SEBI to require companies to disclose the reasons such people give for leaving. Rounds 110, 111 and 120 read ratings, regulators and promoter deals from GDELT's web addresses; departures
of a company's top officers, directors and auditors have not been tested here. The idea comes from that literature,
not from any test-year result of this project, so it is idea 307, with a real fit.

## The bar (METHOD rule 4)

306 tests so far; round 217 adds 1 idea, so **307 tests**, and the bar is **0.05 / 307 = 0.000163**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- GDELT's Global Knowledge Graph (version 2) in Google BigQuery, with round 97's name map, as in rounds 120 and 210.
  GDELT asks to be credited; its data is free to use.
- An article counts as a **departure** when its lower-cased web address, read as words, has one of resign, resigns,
  resigned, resignation, quits, quit or steps with down, together with one of ceo, md, cfo, chairman, director,
  directors, auditor, auditors, independent; and none of sebi, court, minister, government, rbi, cabinet.
- Articles are dated by GDELT's UTC publication day; a signal read at the close of expiry day t uses whole UTC days 1
  to W before day t and trades at the close of day t + 1 (rule 1).

## The book (fixed now)

Round 120's event book on round 10's context: at each monthly expiry, the shares with at least one departure article
in the last W days are sold in equal rupees from the next close to the next expiry, with round 10's returns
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
