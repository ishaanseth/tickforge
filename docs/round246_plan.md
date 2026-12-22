# Round 246 plan: buying stock futures after news of a stock split or bonus issue

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The news for 2015 to
2020 is downloaded from GDELT after this plan is committed; the news for 2021 to 2026 only if a setting qualifies.

## Where the idea comes from (METHOD rule 3)

Correction, 22 December 2026, after the fit: this plan's claim below that no round had used splits or bonus issues
is wrong. Round 130 planned the same purchase on GDELT bonus and split news with 30- and 60-day windows and stopped
at its data check (too few companies flagged); round 40 tried Yahoo's split records. Round 246 is therefore round
130's idea with 180- and 365-day windows, like round 242 after round 241. It was chosen without seeing any return of
round 130's rule, so it still counts as one more test, and nothing else in this plan changes.


Ikenberry, Rankine and Stice (1996, *What do stock splits really signal?*) and Desai and Jain (1997) found that US
shares beat comparable firms by several percent in the year after a stock split is announced, as if markets are slow
to read the managers' confidence that the split signals. Indian companies split their shares and issue bonus shares
(a split in all but name) often, and the news reports them. No round has used splits or bonus issues; rounds 241 to
245 tested other company events in GDELT news. The idea comes from that literature, not from any test-year result of
this project, so it is idea 336, with a real fit.

## The bar (METHOD rule 4)

335 tests so far; round 246 adds 1 idea, so **336 tests**, and the bar is **0.05 / 336 = 0.000149**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- GDELT's Global Knowledge Graph (version 2) in Google BigQuery, with round 97's name map, as in rounds 241 to 245.
  GDELT asks to be credited; its data is free to use.
- An article counts as **a split or bonus** when its lower-cased web address, read as words, has either one of
  split, splits, subdivision with one of stock, share, shares, face, value; or bonus with one of issue, issues,
  share, shares, ratio, record; and none of employee, employees, staff, salary, salaries, sebi, denies, deny, rumour,
  rumours, rumor, reverse, consolidation.
- Articles are dated by GDELT's UTC publication day; the signal read at the close of expiry day t uses whole UTC days
  1 to W before t and trades at the close of day t + 1 (rule 1). BigQuery returns, for each fit expiry, each share
  with an article on UTC days 1 to 365 before it and the age of the latest.
- On a split's or bonus's record day the share price falls by the split ratio. Round 10's returns replace a future's
  day move that is far from its share's with round 8's split-adjusted share return, and how well that handles every
  split and bonus is not checked. So the report lists every held share whose period return is below −25%, so that a
  split booked as a loss can be seen; this is a description and changes nothing in the rule.

## The book (fixed now)

Round 120's event book on round 10's context: at each monthly expiry, the shares with at least one split or bonus
article in the last W days are bought in equal rupees from the next close to the next expiry, with round 10's
returns and `side_cost10` once per period; with fewer than 3 such shares the period is flat. Judged beyond the market
with the fit-year beta, frozen.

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
