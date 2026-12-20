# Round 128 plan: brokers' upgrades and downgrades in the news

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). The news for 2016 to
2020 is downloaded from GDELT after this plan is committed and before any return is looked at; the news for 2021 to
2026 is downloaded only if a setting qualifies on the fit years.

## Where the idea comes from (METHOD rule 3)

Womack (1996, Journal of Finance) found that share prices keep moving after brokers change their recommendations:
for about a month after an upgrade and for up to six months after a downgrade. Indian business news reports brokers'
upgrades and downgrades of listed companies daily. Round 110 used credit-rating agencies' news, which is about debt,
not equity research; no round has used equity brokers' rating changes. The arXiv work on reading headlines for what
happened (Lopez-Lira and Tang 2023, arXiv 2304.07619) is the other source. This idea was not chosen from a test-year
result of this project, so it is idea 218, with a real fit.

## The bar (METHOD rule 4)

217 tests so far; round 128 adds 1 idea, so **218 tests**, and the bar is **0.05 / 218 = 0.000229**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- GDELT's Global Knowledge Graph (version 2) in Google BigQuery, with round 97's name map, as in round 120. GDELT asks
  to be credited; its data is free to use.
- From an article's lower-cased web address, read as words: an **upgrade** has upgrade, upgrades or upgraded; a
  **downgrade** has downgrade, downgrades or downgraded; an address with both, or with any of credit, debt, bond,
  bonds, crisil, icra, care, moody, moodys, fitch, sovereign or outlook, counts as neither.
- Articles are dated by GDELT's UTC publication day; a signal read at the close of expiry day t uses whole UTC days 1
  to W before day t and trades at the close of day t + 1 (rule 1).

## The book (fixed now)

At each monthly expiry, the stock futures of shares with an upgrade article in the last W days and none with a
downgrade are bought in equal rupees, and those with a downgrade and no upgrade are sold in equal rupees, from the
next close to the next expiry, with round 10's returns and `side_cost10` once per period on each side. A period with
fewer than 3 shares on either side is flat. The book's return is the long side's mean less the short side's mean,
judged beyond the market with the fit-year beta, frozen.

**Grid:** W = 30 or 60 days. 2 settings.

## Data check (before any fit)

At least 90% of fit periods must have 3 or more shares on each side for W = 60, or the round stops; W = 30 is fitted
only if it meets the same test.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
