# Crypto round C14 plan: cross-sectional funding factor on Binance perpetuals (market neutral, perpetuals only)

Written and committed before any return was computed and before the data check. Same method as C1 to C13
([`METHOD.md`](METHOD.md)) except where this plan says otherwise: the book is long and short perpetual futures only
(no spot leg), so it is market neutral, and its costs and windows differ, as set out below.

## Where the idea comes from

Crypto idea 29, ranked second for crypto in [`../IDEA_METHODS.md`](../IDEA_METHODS.md) (section 2.3 and the crypto
table, row 2): perpetual-futures funding measures how much traders pay to hold leveraged longs. Coins whose longs pay
the most are crowded with leveraged buyers; the cross-sectional view is that crowded coins do worse than uncrowded ones,
and the short side of the crowded coins also collects the funding (Schmeling, Schrimpf and Todorov, "Crypto carry",
BIS working paper 1087: high carry predicts crashes; Chi, Hao, Hu and Ran, J. Futures Markets 2023: basis is the
strongest cross-sectional predictor of crypto futures returns at daily frequency). Warning from the same page: an
independent 2023 to 2026 replication of a cross-sectional funding factor on 30 Binance perpetuals found an
out-of-sample net Sharpe of only 0.39. Nothing in the test years shaped this specification: it was set from the idea
list before any perpetual return was computed (C12 computed none either; its data check failed before any fit).

What is already tested on Binance coins: spot momentum and low volatility (C6 to C8) and short-term reversal (C10),
all long only on spot. Funding is likely to be high after a coin has risen, so the funding factor may be partly
reversed momentum; this round reports how much (below).

## Data

Binance's public monthly files (`data.binance.vision`, allowed by Ishaan), already on disk under
`data/crypto/binance_um/` and read with [`c12.py`](../../scripts/crypto/c12.py)'s `perp_panel` and `funding_arrays`:
for every USDT-margined perpetual whose name ends in USDT (delisted symbols kept, dated contracts left out), daily
candles (close and quote volume, each day's bar from 00:00 UTC) and every settled funding rate with its time.
Settlement times are rounded to the nearest minute.

## The idea (crypto idea 29)

For each day t (UTC), using data up to day t's close (00:00 UTC of day t + 1) only:

1. **Eligible perpetuals:** at least 90 days of candles up to t, a close on day t, not a stablecoin, fiat or leveraged
   token (C6's `excluded` rule on the name), not pegged (C12's rule: the 30-day close range within 2% of 1), and at
   least 14 funding settlements in the trailing 7-day window (so a coin whose funding file is missing is never read as
   zero funding).
2. **Universe:** the 30 eligible perpetuals with the largest median daily quote volume over the last 30 days (at least
   20 of them present), ties broken by symbol order.
3. **Signal:** the trailing 7-day mean funding per day: the sum of rates settled at or after 00:00 UTC of day t - 6 and
   strictly before 00:00 UTC of day t + 1, divided by 7 (c12's `known` array). Funding intervals of 8, 4 and 1 hours
   occur, so a mean per settlement would not compare coins on different intervals; the per-day mean does (with 8-hour
   intervals it is three times the mean per settlement). A rate settled at exactly 00:00 UTC of day t + 1 is not used.
4. **Book:** long the 5 universe coins with the lowest signal, short the 5 with the highest, each at weight 1/5 of
   capital (long side +1, short side -1, dollar neutral), ties broken by the universe order (larger volume first).
   With fewer than 10 universe coins that have a signal, there is no book for that period (cash).
5. **Timing (rule 1 of [`../METHOD.md`](../METHOD.md), trade at the next close):** the book read at day t's close is
   traded at day t + 1's close (00:00 UTC of day t + 2) and earns from day t + 2's return on. The task asked for a book
   formed "at 00:00 UTC and held to the next day's 00:00 close"; under rule 1 the trade happens one close after the
   signal, so the signal is one day older than that wording. The signal is a 7-day mean, so the lag matters little.

**Rebalance grid (one idea, two settings):**

- **daily:** a new book every day t, held over day t + 2 only (so it is replaced at every close);
- **weekly:** a new book each Sunday t, traded at Monday's close and held over days t + 2 to t + 8 (as C6 and C12).

The setting is chosen on the fit by the best Sharpe among the settings that qualify; if none qualifies, nothing is
tested.

**P&L per day d** with weights w (positive long, negative short): sum over coins of w × (perpetual return over day d −
funding paid over day d), where the funding paid over day d is the sum of rates settled after 00:00 UTC of day d and up
to 00:00 UTC of day d + 1 (c12's `paid` array, the interval that day's close-to-close return covers). A long pays
positive funding and receives negative funding; a short receives positive funding and pays negative funding. If a held
perpetual lacks a close on a day (a gap or a delisting), it earns nothing that day and, if it stopped trading, stays at
zero until the book is replaced. Weights are treated as fixed within each holding period, as in earlier rounds.

**Capital and returns:** per unit of capital, with each side's notional equal to the capital (gross exposure twice the
capital); margin is assumed covered by the capital, and no interest is earned on it.

## Costs

**0.07% a side** on each perpetual's change in weight (0.05% fee plus 0.02% slippage, typical of Indian crypto
derivatives exchanges), charged on the return of the trade day (the day t + 1 close), as in C6 and C12. Opening and
closing a full long-short book (gross 2) therefore costs 0.28% of capital.

## Reported beside (not judged)

- Returns before costs; the **price part** (sum of w × perpetual return) and the **funding part** (minus sum of w ×
  funding paid) separately; turnover; average number of coins held.
- **Is it more than reversed momentum?** The mean (over signal days) cross-sectional Spearman rank correlation, within
  the 30-coin universe, between the funding signal and the 7-day past return (day t's close against day t - 7's).
  Beside it, a **7-day reversal long-short book** built the same way (long the 5 lowest 7-day returns, short the 5
  highest, same timing, costs and setting), the correlation of its monthly returns with the funding book's, and the
  funding book's intercept (annualised) and its Newey-West t from a regression of the funding book's monthly returns
  on the reversal book's.
- **Indian-tax view, kept simple:** 30% of each positive month taken away, with no relief for losing months. It ignores
  TDS, the split between derivatives income and other income, and set-off rules, and is only a rough guide.
- Long side and short side separately (against the capital of one side), and the two halves of the test, if a test is
  run; twice the costs.

## Data check (before any fit)

At least 20 eligible perpetuals (rule 1 above, funding count included) on at least 90% of fit days. If the check fails,
nothing is fitted.

## Windows and the bar

Binance's USDT perpetuals start in September 2019 and few existed before mid-2020 (C12's check found too few eligible
coins in early 2020), so the usual crypto split (fit 2015 to 2020, test 2021 to November 2026) is impossible. This
round **fits on 1 June 2020 to 31 December 2022 and tests once on 1 January 2023 to 30 November 2026**. Qualify on the
fit with a Newey-West t of at least 2 and more than half the calendar years (2020 from June, 2021, 2022) up.

Crypto idea 29; with the ideas counted in this batch the count is 30 and the bar is **0.05 / 30 = 0.00167**, with the
6-month block bootstrap and the 1.5-times-costs check (rule 4).
