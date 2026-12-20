# Round 130 plan: bonus issues and stock splits in the news

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The news for 2016 to
2020 is downloaded from GDELT after this plan is committed and before any return is looked at; the news for 2021 to
2026 is downloaded only if a setting qualifies on the fit years.

## Where the idea comes from (METHOD rule 3)

Ikenberry, Rankine and Stice (1996) found that US shares kept drifting up for a year after a split announcement, and
Indian event studies of bonus issues and splits report gains around the announcement and, in some samples, after it.
Round 40 tried to buy on the ex-date with Yahoo's split records, but Yahoo's coverage of Indian splits and bonuses was
too thin and its data check failed. This round reads the announcement itself from GDELT's web addresses, as round 120
read promoter deals. It was not chosen from a test-year result of this project, so it is idea 220, with a real fit.

## The bar (METHOD rule 4)

219 tests so far; round 130 adds 1 idea, so **220 tests**, and the bar is **0.05 / 220 = 0.000227**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- GDELT's Global Knowledge Graph (version 2) in Google BigQuery, with round 97's name map, as in rounds 120 and 127.
  GDELT asks to be credited; its data is free to use.
- An article counts as a **bonus or split** when its lower-cased web address, read as words, has either "bonus" with
  one of issue, issues, share, shares, ratio, record, or one of split, splits with one of stock, share, shares, face,
  value; and none of salary, employee, employees, staff, diwali, demerger, court, sebi, penalty.
- Articles are dated by GDELT's UTC publication day; a signal read at the close of expiry day t uses whole UTC days 1
  to W before day t and trades at the close of day t + 1 (rule 1).

## The book (fixed now)

Round 120's event book on round 10's context: at each monthly expiry, the shares with at least one bonus-or-split
article in the last W days are bought in equal rupees from the next close to the next expiry, with round 10's returns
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

About 0.2 TB for the fit years (about $1.10), logged before it runs; about as much again for the test years.
