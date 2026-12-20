# Round 124 plan: cash-and-carry on the dearest stock futures

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 10's
cache, round 8's share files and round 103's Yahoo dividend files, and downloads nothing.

## Where the idea comes from (METHOD rule 3)

A stock future should trade at the share price grossed up by the cost of money less expected dividends. Buying the
share and selling its future (cash-and-carry) locks in the gap until expiry, when the future settles at the share's
closing price; India's arbitrage mutual funds run exactly this trade. Studies of NSE futures pricing (Gupta and Singh,
NSE working paper on price discovery and arbitrage efficiency; Samarakoon and Pradhan 2024 on Nifty futures
mispricing) find that the gap moves around fair value, especially for single stocks, and that limits on short
selling shares make cheap futures hard to arbitrage while dear ones can be sold against bought shares. The idea here:
the dearest stock futures pay more than the market's average carry, even after the costs of the trade. Round 76
traded the futures' price level and rounds 67 and 73 the futures' carry as a sign of where prices go; none held the
locked arbitrage. The idea was not chosen from a test-year result of this project, so it is idea 214, with a real
fit.

## The bar (METHOD rule 4)

213 tests so far; round 124 adds 1 idea, so **214 tests**, and the bar is **0.05 / 214 = 0.000234**, with the
bootstrap and 1.5-times-costs checks.

## The trade (fixed now)

- **Signal at expiry day t:** for each share with a next-month stock future (round 10's `contract` and `price`) and an
  NSE share close on day t (round 8's files, EQ series), the annualised gap (F / S − 1) × 365 / (calendar days from t
  to the future's expiry).
- **Eligible:** the share also has a share close and a future that traded (contracts above zero) on day t + 1.
- **The book:** at the close of t + 1, buy the shares of the N eligible names with the largest gap at t and sell
  their futures, in equal rupees, held to expiry (round 10's periods). Each position earns F / S − 1 at t + 1's
  closes, plus any ordinary dividend with an ex-date after t + 1 and on or before expiry, as a share of Yahoo's close
  the day before (round 103's files; a dividend above 2% of the price is taken to be adjusted in the future by NSE and
  is not added). The future converges to the share's close at expiry, so nothing else moves the position.
- **Costs at 2026 rates:** buying the shares (round 8's buy side, with its 0.1% slippage), selling the future (round
  10's sale charges and slippage), and the 0.1% securities transaction tax on delivery at expiry.
- **Judged against the market's own carry:** each period, the book's return net of costs minus the equal-weighted
  return before costs of the same trade on every eligible name. The difference has no market exposure, so no beta is
  fitted.
- **Grid:** N = 10 or 20. 2 settings.

## Data check (before any fit)

At least 90% of fit periods must have 4N eligible names; otherwise that N is dropped.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of periods skipped; the best fit Sharpe is frozen.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
