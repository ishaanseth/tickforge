# Crypto round C17 plan: one pre-registered five-signal ensemble on Binance perpetuals (market neutral)

Written and committed before any return was computed and before the data check. Same method as C1 to C16
([`METHOD.md`](METHOD.md)), with C14's perpetuals-only set-up ([`C14_plan.md`](C14_plan.md)): a long-short book of
USDT-margined perpetual futures only, so it is market neutral, with C14's costs, windows and funding accounting.

## Where the idea comes from

Crypto idea 32, ranked third for crypto in [`../IDEA_METHODS.md`](../IDEA_METHODS.md) (section 2.6, point 5: a single
ensemble, fixed before the data is touched, counts as one idea). Warning from section 1 of the same page: combining
weak signals rarely works. K signals with Sharpe s and average correlation ρ combine to at most about s/√ρ; with s = 0.4
and ρ = 0.15 the ceiling is about 1.0, below the Sharpe of about 1.45 the crypto bar asks for over a four-year test.
India rounds 50, 62, 88, 170, 229 and 251 to 253 combined parts with little edge and failed as this predicts. This round
is run anyway, as one counted idea, because crypto perpetuals give one signal (funding) with a payoff built in and the
other four are standard crypto cross-sectional effects (momentum, short-term reversal, low volatility, volume shocks);
the round reports each signal's own fit Sharpe and their correlations so the ceiling can be read off.

Already tested on these perpetuals: C14's funding factor alone (30 coins, 5 a side; did not qualify on the fit). On
Binance spot, long only: momentum and low volatility (C6 to C8) and short-term reversal (C10). This ensemble differs in
universe (50 coins), book (10 a side, long and short), and in combining the five, so it is counted as a new idea.

## Data

Binance's public monthly files, already on disk under `data/crypto/binance_um/`, read with
[`c12.py`](../../scripts/crypto/c12.py)'s `perp_panel` and `funding_arrays` (as C14): for every USDT-margined perpetual
ending in USDT (delisted symbols kept, dated contracts left out), daily candles (close and quote volume, each day's bar
from 00:00 UTC) and every settled funding rate with its time, rounded to the nearest minute.

## The idea (crypto idea 32), fixed now

For each day t (UTC), using data up to day t's close (00:00 UTC of day t + 1) only:

1. **Eligible perpetuals:** at least 90 days of candles up to t, a close on day t, not a stablecoin, fiat or leveraged
   token (C6's `excluded` rule on the name) and not pegged (C12's and C14's rule: the 30-day close range within 2% of 1).
2. **Universe:** the 50 eligible perpetuals with the largest median daily quote volume over the last 30 days (at least
   20 days present), ties broken by symbol order.
3. **Five signals**, each a number per universe coin at day t (closes c, quote volumes v):
   - (a) **funding:** the trailing 7-day mean settled funding per day, as C14: the sum of rates settled at or after
     00:00 UTC of day t − 6 and strictly before 00:00 UTC of day t + 1, divided by 7. Missing (not zero) unless the
     window holds at least 14 settlements, so a missing funding file is never read as zero funding.
   - (b) **momentum skipping a day:** c[t − 1] / c[t − 31] − 1.
   - (c) **7-day return:** c[t] / c[t − 7] − 1.
   - (d) **30-day realised volatility:** the standard deviation (ddof 1) of the 30 daily log returns ending on day t,
     all 30 present.
   - (e) **volume shock:** the mean daily quote volume over days t − 6 .. t (all 7 present) divided by the median
     daily quote volume over the 60 days before that, t − 66 .. t − 7 (at least 50 present).
4. **Scored coins:** universe coins with all five signals present. With fewer than 20 scored coins there is no book
   that day (cash).
5. **Z-scores:** each signal is z-scored across the scored coins of day t (minus the cross-sectional mean, divided by
   the cross-sectional standard deviation, ddof 0; a signal with zero spread gets z = 0 for every coin). No winsorising
   or other transform.
6. **Signs, set from the fit years only:** for each signal, the mean over fit signal days of the cross-sectional
   Spearman rank correlation, across that day's scored coins, between the signal at t and the perpetual's price return
   over the next day (c[t + 1] / c[t] − 1, coins with that return present, at least 20 of them). Signal days are the
   days t with t and t + 1 both in the fit window. A positive (or zero) mean gives sign +1, a negative mean −1. The
   signs are computed once on the fit and frozen for the test.
7. **Score:** the equal-weight mean of the five signed z-scores.
8. **Book:** long the 10 scored coins with the highest score, short the 10 with the lowest, each at weight 1/10 of
   capital (dollar neutral, gross exposure 2). Ties broken by universe order (larger volume first).
9. **Timing (rule 1 of [`../METHOD.md`](../METHOD.md)):** the book read at day t's close is traded at day t + 1's close
   (00:00 UTC of day t + 2) and held over day t + 2 only; a new book every day.

**No grid:** one setting. Nothing is chosen on the fit except the five signs in step 6, which are part of the idea.

**P&L per day d** (as C14): sum over coins of w × (perpetual return over day d − funding paid over day d), with funding
paid over day d the sum of rates settled after 00:00 UTC of day d and up to 00:00 UTC of day d + 1 (c12's `paid`). A
long pays positive funding; a short receives it. A held perpetual without a close on a day earns nothing that day.
Returns are per unit of capital (each side's notional equal to the capital); no interest on margin.

## Costs

**0.07% a side** on each perpetual leg's change in weight (0.05% fee plus 0.02% slippage), charged on the trade day,
as C14.

## Reported beside (not judged)

- For each signal: its fit sign and fit mean rank correlation with the next-day return (and with the return of day
  t + 2, the day the book actually earns), and its **own fit Sharpe**: the same 10-a-side book on that signed signal
  alone (same universe, scored coins, timing and costs), after and before costs. Also the average pairwise correlation
  of the five single-signal books' daily returns on the fit, and the s/√ρ ceiling it implies.
- For the ensemble: returns before costs; the **price part** and the **funding part** separately; turnover; average
  number of coins held; long side and short side separately.
- **Indian-tax view, kept simple:** 30% of each positive month taken away, with no relief for losing months. It ignores
  TDS, the split between derivatives income and other income, and set-off rules, and is only a rough guide.
- If a test is run: twice the costs, and the two halves of the test.

## Data check (before any fit)

At least **40 eligible perpetuals** (rule 1 above) on at least 90% of fit days. The number of scored coins in the top 50
is reported beside. If the check fails, nothing is fitted and nothing is tested.

## Windows and the bar

As C14: **fit 1 June 2020 to 31 December 2022, one test 1 January 2023 to 30 November 2026**. Qualify on the fit with a
Newey-West t of at least 2 and more than half the calendar years (2020 from June, 2021, 2022) up, after costs.

Crypto idea 32; the count is 32 and the bar is **0.05 / 32 = 0.00156**, with the 6-month block bootstrap and the
1.5-times-costs check (rule 4).
