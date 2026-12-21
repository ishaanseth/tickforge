# Round 234 plan: Indian metal shares after copper moves

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Hong, Torous and Valkanov (2007, *Do industries lead stock markets?*) found that the returns of industries that supply
raw materials, metals among them, lead the market, and argue that investors are slow to work out what news in one
market means for another. Copper is priced in London and New York every day, while Indian metal shares (Hindalco,
Vedanta, Hindustan Copper, NALCO, the steel makers) are priced in Mumbai. If Indian investors are slow to price a move
in world metal prices, the Nifty Metal index should do better than the Nifty after copper has risen. Round 215 used the
copper-to-gold ratio as a sign for the whole Nifty; copper as a sign for the metal sector against the Nifty has not
been tested. The idea is this project's own reasoning from that paper, not from any test-year result, so it is idea
324, with a real fit.

## The bar (METHOD rule 4)

323 tests so far; round 234 adds 1 idea, so **324 tests**, and the bar is **0.05 / 324 = 0.000154**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- Round 215's Yahoo closes for COMEX copper futures (`HG=F`) and round 6's Nifty Metal index.
- At each month's last NSE trading day t, copper's return over the last L months, from the latest copper closes dated
  before t and before the day L months earlier (rule 2).

## The rule (fixed now)

Round 6's hedged sector book (`book6`): from the close after t, hold the Nifty Metal basket against a Nifty futures
short of the same value while copper's L-month return is positive, and nothing otherwise, until the next month-end
reading; round 6's costs. Judged beyond the Nifty with the fit-year beta, frozen.

**Grid:** L = 1 or 3 months. 2 settings.

## Data check (before any fit)

At least 90% of fit months must have a reading, or the round stops.

## Fit and test

- Fit on January 2009 to December 2020. A setting qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.

## Cost of the data

Nothing: rounds 6 and 215's Yahoo files.
