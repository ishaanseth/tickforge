# Round 243 plan: selling stock futures after news of an acquisition

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The news for 2015 to
2020 is downloaded from GDELT after this plan is committed; the news for 2021 to 2026 only if a setting qualifies.

## Where the idea comes from (METHOD rule 3)

Loughran and Vijh (1997, *Do long-term shareholders benefit from corporate acquisitions?*) and Rau and Vermaelen
(1998) found that acquiring firms do worse than comparable firms for years after their deals, as if markets are too
hopeful at the announcement; Moeller, Schlingemann and Stulz (2005) found large losses for acquirers' shareholders.
India's F&O companies announce acquisitions often in the news. Rounds 210 and 218 sold after equity raising and
capacity expansion, two other kinds of growth spending; acquisitions have not been tested. The idea comes from that
literature, not from any test-year result of this project, so it is idea 333, with a real fit.

## The bar (METHOD rule 4)

332 tests so far; round 243 adds 1 idea, so **333 tests**, and the bar is **0.05 / 333 = 0.000150**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- GDELT's Global Knowledge Graph (version 2) in Google BigQuery, with round 97's name map, as in rounds 241 and 242.
  GDELT asks to be credited; its data is free to use.
- An article counts as **an acquisition** when its lower-cased web address, read as words, has one of acquire,
  acquires, acquiring, acquisition, acquisitions, takeover, takeovers, buyout; and none of sebi, court, penalty,
  probe, denies, deny, rumour, rumours, rumor, talent, land, customer, customers. A company named in such an article
  may be the buyer or the target; most F&O companies in such news are buyers, and the rule does not try to tell them
  apart.
- Articles are dated by GDELT's UTC publication day; the signal read at the close of expiry day t uses whole UTC days
  1 to W before t and trades at the close of day t + 1 (rule 1). BigQuery returns, for each fit expiry, each share
  with an article on UTC days 1 to 365 before it and the age of the latest.

## The book (fixed now)

Round 120's event book on round 10's context: at each monthly expiry, the shares with at least one acquisition article
in the last W days are sold in equal rupees from the next close to the next expiry, with round 10's returns and
`side_cost10` once per period; with fewer than 3 such shares the period is flat. Judged beyond the market with the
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

About 0.2 to 0.3 TB for the fit years (about $1.50), dry-run and logged first; about as much again for the test years.
