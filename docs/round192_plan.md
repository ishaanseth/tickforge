# Round 192 plan: long-term winners in stock futures

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 69 tested De Bondt and Thaler's long-term reversal on stock futures, buying the shares that fell most over the
three years before the last one and selling those that rose most. On its fit years, February 2013 to December 2020,
it lost 25% to 28% a year beyond the market (Newey-West t −3.5): in Indian stock futures the long-term winners kept
beating the long-term losers. Nothing qualified, so round 69 never ran on 2021 to 2026. Round 39's mirror on shares
(2010 to 2016, against the Nifty only, with no short side) found nothing, but that was a long-only book with a
different universe. This round turns round 69's rule round on round 10's long-short book. It was chosen from round
69's fit result, not from any test year, so under rule 3 it may be tested on 2021 to 2026; its fit years (July 2016 to
December 2020) lie inside the years it was chosen from, so the fit is a check, not evidence. It is idea 282.

## The bar (METHOD rule 4)

281 tests so far; round 192 adds 1 idea, so **282 tests**, and the bar is **0.05 / 282 = 0.000177**, with the
bootstrap and 1.5-times-costs checks.

## The rule

Round 10's long-short stock futures book from the close after each monthly expiry to the next. Each future's share
is scored by its compounded return over share-file days 253 to 756 before the signal day (the three years before the
last one), from round 134's share returns, with at least 80% of those days present (round 69's score with its sign
turned round). The N highest are bought and the N lowest sold. **Grid:** N = 10 or 20. 2 settings.

## Data check (before any fit)

Round 10's check: at most 10% of fit periods may have fewer than 4N scored futures.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of periods skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
