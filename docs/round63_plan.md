# Round 63 plan: changes in call and put implied volatility

Written and committed before any rule of this round was run on any years. It is the first round under the
point-in-time rules of [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

An, Ang, Bali and Cakici (2014, *The Joint Cross Section of Stocks and Options*, Journal of Finance) found that US
stocks whose at-the-money call implied volatility rose most over the past month earn more the next month, and those
whose put implied volatility rose most earn less: option traders with news act in options first. The idea is taken
from that paper. Round 10 tested a different signal from the same data, the level of the call-put volatility spread
(idea 58), which lost 0.9% a year on 2021 to 2026; that result did not shape this one, which uses only the month's
change. No rule of this round has been run on any years.

## The bar (METHOD rule 4)

Rounds 1 to 62 and the fund test made 126 tests. Round 63 adds 1 idea, so **127 tests**, and the bar is
**0.05 / 127 = 0.000394**. A test passes only with a positive mean, more than half its calendar years up, a one-sided
Newey-West p (6 lags) below the bar, a one-sided circular block bootstrap p (blocks of 6 months, 20,000 draws) below
the bar, and a one-sided Newey-West p below 0.05 at 1.5 times the costs. Returns are judged beyond the market, as in
round 10, with the beta frozen from the fit.

## The idea (127), and its grid

- **Data:** round 10's stock futures and stock options (each monthly expiry day's file, options of the next expiry),
  and round 10's split-adjusted share returns. No new files.
- **The signal (METHOD rules 1 and 2), on each monthly expiry day E with an earlier expiry day A:** for each stock,
  the at-the-money call and put implied volatilities on E, from options of the next expiry, at the strike nearest the
  next-expiry future's price that has both a call and a put with a valid volatility (round 10's `valid_ivs`); and the
  same on A, from options of the expiry that falls on E. ΔC is the change in the call's volatility from A to E, ΔP the
  change in the put's. Everything comes from files published by E's close.
- **Scores:** "both", ΔC − ΔP (the paper's combined signal); "call", ΔC alone; "put", −ΔP alone.
- **The book:** round 10's: on the trading day after E, at its close (the next close after the signal), buy the near
  futures of the N highest scores and sell those of the N lowest, equal weights, held to the next expiry's close, with
  round 10's corporate-action rule and stock futures costs. A month with fewer than 4N stocks counts as zero and as
  skipped.
- **Grid:** score = both, call or put; N = 10 or 20. 6 grid points.

## Fit and test

- **Fit:** expiries July 2016 to December 2020, beyond the market as round 10 does it. A grid point qualifies with a
  Newey-West t of at least 2, more than half its calendar years up and no more than 10% of months skipped. Among
  qualifiers, the highest fit Sharpe ratio is frozen in a commit, with its fit beta.
- **Test:** expiries January 2021 to November 2026, run once, only if something is frozen, judged by rule 4. Also
  reported: twice the costs, 2021 to 2023 and 2024 on, and each side alone.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check: how many stocks have both changes on each expiry day of the fit years.
4. Fit, and the frozen rule if any, committed.
5. Fit years before costs (description only).
6. Test once, committed as run, if anything was frozen.
7. Write-up.
