# Round 78 plan: short-term reversal in stock futures

Written and committed before these rules were run on any years, under [`METHOD.md`](METHOD.md), on round 66's data.

## Where the ideas come from (METHOD rule 3)

Short-term reversal is one of the oldest findings in stock returns: last week's losers tend to beat last week's
winners over the next week or two (Jegadeesh 1990, Lehmann 1990), and the effect is reported as stronger in emerging
markets. Every stock-futures round so far held positions from one monthly expiry to the next. Round 49 tested a
one-month residual reversal on that monthly book; no round has traded reversal over one or two weeks. Neither idea
was chosen from a result of this project, so both are new ideas (154 and 155) with a real fit on 2010 to 2020.

- **154. Weekly reversal:** score each stock future by its return over the last L trading days. Buy the N with the
  lowest score and sell the N with the highest.
- **155. Residual weekly reversal:** the same, with each day's return less the stock's beta times the Nifty future's
  return, beta from the previous 250 trading days (at least 120 of them).

## The bar (METHOD rule 4)

153 tests so far; round 78 adds 2 ideas, so **155 tests**, and the bar is **0.05 / 155 = 0.000323**, with the
bootstrap and 1.5-times-costs checks.

## Data and book

- Round 66's context (`longfo.load_long()`): every stock future's daily rows from January 2010.
- **Daily returns:** the near contract held from the previous day's close (rolled at each expiry's close), with round
  10's prices; a move beyond 20% in a day (most often a split or bonus) counts as missing.
- **The book:** every L trading days, the scores read at day t's close set equal-weighted positions, 1/N a name on
  each side, held from the close of day t+1 (rule 1) for L days. Only names with a return on every day of the
  lookback qualify.
- **Costs:** round 10's per-rupee round trip (`side_cost10`) for every rupee bought or sold at a rebalance, and for
  every rupee held through an expiry, which rolls.
- **Monthly returns:** daily returns summed by calendar month, beyond the market with the beta to the Nifty future
  fitted on the fit years and frozen.

## Grid (fixed now)

For each idea: L = 5 or 10 trading days, N = 10 or 20. 4 settings an idea.

## Data check (before any fit)

At least 90% of fit-year trading days must have at least 2N (that is, 40) stock futures with scores for both ideas.

## Fit and test

- Fit on months February 2010 (February 2011 for 155, which needs a year of betas) to December 2020. A setting
  qualifies with a Newey-West t of at least 2, more than half the calendar years up and at most 10% of months
  skipped. Each idea freezes its best qualifying setting by fit Sharpe, with its beta.
- Before costs on the fit years: a description only.
- Each frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
