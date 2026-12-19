# Round 64 plan: realised volatility against implied volatility

Written and committed before any rule of this round was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Bali and Hovakimian (2009, *Volatility Spreads and Expected Stock Returns*, Management Science) found that US stocks
whose recent realised volatility is high against their option-implied volatility earn more the next month, and those
whose implied volatility is high against realised earn less. The idea is taken from that paper. Round 12 used the
same gap to choose which straddles to sell (idea 68, which did not qualify on its fit years and was never tested);
here the gap ranks stock futures instead. Round 63 found that the month's change in implied volatility says nothing;
that did not shape this plan, which follows the paper's own signal. No rule of this round has been run on any years.

## The bar (METHOD rule 4)

127 tests so far; round 64 adds 1, so **128 tests**, and the bar is **0.05 / 128 = 0.000391**, with the bootstrap and
1.5-times-costs checks.

## The idea (128), and its grid

- **Data:** round 10's stock futures, stock options and split-adjusted share returns. No new files.
- **The signal, on each monthly expiry day E (METHOD rules 1 and 2):** implied volatility is the mean of the
  at-the-money call and put volatility at the strike nearest the next-expiry future with both (round 12's `atm_iv`);
  realised volatility is the annualised standard deviation of the share's daily returns over the L trading days to
  E's close, with at least 80% of those days present. The score is realised less implied.
- **The book:** round 10's, from the next day's close to the next expiry, N stocks a side, beyond the market.
- **Grid:** L = 21 or 63 days; N = 10 or 20. 4 grid points.

## Fit and test

As round 63: fit on expiries July 2016 to December 2020 (t of at least 2, more than half the years up, at most 10%
of months skipped; the highest fit Sharpe frozen with its beta); test once on January 2021 to November 2026 under
rule 4, if anything is frozen.

## Order of work

Plan; code and tests; data check; fit and frozen rule; fit before costs (description only); test once if anything
is frozen; write-up.
