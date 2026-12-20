# Round 146: peer momentum from return-based industries

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Moskowitz and Grinblatt (1999) found that industry momentum, buying shares in industries that rose over the past six
months and selling those in industries that fell, explains much of stock momentum; Hoberg and Phillips (2018) found
the same with industries learned from firms' own text. This project has no industry codes for NSE shares, so the
industries here are learned from returns: shares whose daily returns move together form a group. A share is scored
by its peers' past six-month return, leaving itself out. Round 25 scored shares by their companions' last-month
return less their own (a catch-up rule); no round has used peers' six-month momentum alone. This idea was not chosen
from a test-year result of this project, so it is idea 236, with a real fit.

## The bar (METHOD rule 4)

235 tests so far; round 146 adds 1 idea, so **236 tests**, and the bar is **0.05 / 236 = 0.000212**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 8's split-adjusted share returns matched to stock-futures symbols on round 8's calendar (round 133's matcher
cache), and round 8's Nifty futures returns. A signal read at the close of expiry day t uses share returns up to and
including day t and trades at the close of day t + 1 (rule 1).

## The score (fixed now)

At each expiry t, among that day's stock-futures stocks:

- **Groups:** each stock's daily return less the cross-sectional mean return that day, over the 250 share-file days
  ending at t (at least 200 valid); correlations between stocks over the days both have; average-linkage
  hierarchical clustering on 1 - correlation, cut into 20 groups.
- **Score:** the mean of the other group members' compounded returns over the 126 share-file days ending at t (each
  with at least 100 valid days); groups with fewer than 3 members score nothing. Higher is bought.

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
