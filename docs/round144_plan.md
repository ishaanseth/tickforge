# Round 144 plan: the tone of quarterly-results news

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The news for March 2016
to 2020 is downloaded from GDELT after this plan is committed and before any return is looked at; the news for 2021
to 2026 is downloaded only if a setting qualifies on the fit years.

## Where the idea comes from (METHOD rule 3)

Prices keep drifting in the direction of earnings news for weeks after it (post-earnings-announcement drift; Bernard
and Thomas 1989), and Tetlock, Saar-Tsechansky and Macskassy (2008) found that the share of negative words in news
about a firm predicts both its next earnings and its returns. Indian quarterly results come out in four seasons a
year and are reported widely. Without earnings data, the tone of the articles about a company's results stands in for
its earnings surprise. Rounds 94 and 97 used the tone of all company news; none used the tone of results news alone.
This idea was not chosen from a test-year result of this project, so it is idea 234, with a real fit.

## The bar (METHOD rule 4)

233 tests so far; round 144 adds 1 idea, so **234 tests**, and the bar is **0.05 / 234 = 0.000214**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- GDELT's Global Knowledge Graph (version 2) in Google BigQuery, with round 97's name map, as in rounds 120 to 130.
  GDELT asks to be credited; its data is free to use.
- An article counts as **results news** when its lower-cased web address, read as words, has a results word
  (result, results, profit, profits, earnings, revenue, quarterly) and a period word (q1, q2, q3, q4, quarter,
  quarterly, fy, standalone, consolidated, yoy). Its tone is GDELT's average tone (the first field of V2Tone).
- Articles are dated by GDELT's UTC publication day; a signal read at the close of expiry day t uses whole UTC days 1
  to 90 before day t and trades at the close of day t + 1 (rule 1).

## The score (fixed now)

The article-weighted mean tone of a company's results news over the 90 days; at least 3 articles are needed. Higher is
bought.

## The book (fixed now)

Round 10's monthly long-short stock-futures book through `futbook.run`: the n highest scores bought and the n lowest
sold in equal rupees from the next close to the next expiry, with round 10's costs, judged beyond the market with the
fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Data check (before any fit)

The 54 fit periods must have at least 4n scored stocks in at least 90% of periods for n = 10, or the round stops.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.

## Cost of the data

About 0.2 TB for the fit years (about $1.10), logged before it runs; about as much again for the test years.
