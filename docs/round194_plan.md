# Round 194 plan: dear-looking against cheap-looking share prices in stock futures

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Birru and Wang (2016, "Nominal price illusion", Journal of Financial Economics) find that investors expect shares with
a low price per share to have more room to rise, overpay for them, and earn less on them later; shares with a high
price per share are neglected and earn more. India's market is full of new retail traders, and a price of Rs 50
"looks cheap" next to one of Rs 5,000 whatever the company's size. NSE sets each stock future's lot size so that a lot
is worth about the same, so a futures book can buy and sell by price per share without being skewed in rupees. No
round has used the price per share. This idea was not chosen from a test-year result of this project, so it is idea
284, with a real fit.

## The bar (METHOD rule 4)

283 tests so far; round 194 adds 1 idea, so **284 tests**, and the bar is **0.05 / 284 = 0.000176**, with the
bootstrap and 1.5-times-costs checks.

## The book

Round 10's long-short stock futures from the close after each monthly expiry to the next. Each future is scored at
the signal expiry by the logarithm of its next-expiry future's price that day (round 10's `contract` and `price`):
the N highest are bought and the N lowest sold. **Grid:** N = 10 or 20. 2 settings.

## Data check (before any fit)

Round 10's check: at most 10% of fit periods may have fewer than 4N scored futures.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of periods skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
