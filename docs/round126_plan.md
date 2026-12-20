# Round 126 plan: stocks on the edge of the market's network

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 10's
cache and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Pozzi, Di Matteo and Aste (2013, "Spread of risk across financial markets: better to invest in the peripheries",
Scientific Reports; arXiv 1306.0456) built networks from the correlations of stock returns and found that portfolios
of peripheral stocks, the ones least tied to the rest, did better than portfolios of central ones, with less risk.
The simplest measure of how central a stock is in such a network is its strength: its average correlation with every
other stock. Round 91 used the market's average correlation to time the Nifty; no round has ranked stocks by their own
place in the network. The paper was found while searching arXiv at the user's request. It is idea 216, with a real
fit.

## The bar (METHOD rule 4)

215 tests so far; round 126 adds 1 idea, so **216 tests**, and the bar is **0.05 / 216 = 0.000231**, with the
bootstrap and 1.5-times-costs checks.

## The rule (fixed now)

- **Score at expiry day t:** minus the stock's average correlation of daily share returns (round 10's cash returns)
  with every other stock that has a stock future on day t, over the 250 trading days ending at t. A stock needs 200
  days with a return; a pair's correlation uses the days both have.
- **The book:** round 10's monthly long-short stock-futures book: buy the N most peripheral (highest score), sell
  the N most central, from the close after the expiry to the next expiry, judged beyond the market.
- **Grid:** N = 10 or 20. 2 settings.

## Data check, fit and test

Round 10's, through `futbook`: every fit month needs 4N scored stocks, with no more than 10% of months short. Fit on
expiries July 2016 to December 2020; a setting qualifies with a Newey-West t of at least 2, more than half the years
up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta; the frozen rule runs once on
January 2021 to November 2026 and passes only on rule 4.
