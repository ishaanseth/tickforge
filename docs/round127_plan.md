# Round 127 plan: order wins in the news

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The news for 2015 to
2020 is downloaded from GDELT after this plan is committed and before any return is looked at; the news for 2021 to
2026 is downloaded only if a setting qualifies on the fit years.

## Where the idea comes from (METHOD rule 3)

Indian listed companies, above all in capital goods, defence, railways and infrastructure, announce large orders and
contracts, and Indian business news reports them under headlines such as "BEL bags orders worth ...". Event studies
of contract awards (for example McConnell and Nantell-style announcement studies, and Indian studies of order-inflow
announcements by engineering firms) find gains around the news, and the arXiv work on trading from headlines (Lopez-Lira
and Tang 2023, arXiv 2304.07619) suggests that markets take some kinds of good news in slowly. No round has used order
or contract wins; round 120 read promoter deals and buybacks from the same kind of source, and its promoter-buying
idea had too few events. This idea was not chosen from a test-year result of this project, so it is idea 217, with a
real fit.

## The bar (METHOD rule 4)

216 tests so far; round 127 adds 1 idea, so **217 tests**, and the bar is **0.05 / 217 = 0.000230**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- GDELT's Global Knowledge Graph (version 2) in Google BigQuery, with round 97's name map, as in round 120. GDELT asks
  to be credited; its data is free to use.
- An article counts as an **order win** when its lower-cased web address, read as words, has an order word (order,
  orders, contract, contracts) and a winning word (bag, bags, bagged, win, wins, won, secure, secures, secured,
  receive, receives, received, gets, bags, grabs, lands, bag), and none of court, sebi, tribunal, nclt, penalty, tax,
  gst, demand, notice, cancel, cancels, cancelled, terminate, terminates, terminated, loses, lost.
- Articles are dated by GDELT's UTC publication day; a signal read at the close of expiry day t uses whole UTC days 1
  to W before day t and trades at the close of day t + 1 (rule 1).

## The book (fixed now)

Round 120's event book on round 10's context: at each monthly expiry, the shares with at least one order-win article
in the last W days are bought in equal rupees from the next close to the next expiry, with round 10's returns and
`side_cost10` once per period; with fewer than 3 such shares the period is flat. Judged beyond the market with the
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

About 0.2 TB for the fit years (about $1.30), logged before it runs; about as much again for the test years.
