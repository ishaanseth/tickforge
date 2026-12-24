# Crypto round C18 plan: buying perpetuals after a leverage flush (open interest and price fall together)

Written and committed before any return of this idea was computed and before the data check. The only things looked at
so far are the names, sizes and column layout of Binance's metrics files. Same method as C1 to C17
([`METHOD.md`](METHOD.md)), with C14's perpetual-futures costs and funding accounting, except where this plan says
otherwise.

## Where the idea comes from

Crypto idea 33, ranked fifth for crypto in [`../IDEA_METHODS.md`](../IDEA_METHODS.md) and the last of that list still
untested. When leveraged longs are margin-called, their exchange sells for them whatever the price (the margin spiral of
Brunnermeier and Pedersen, 2009, "Market liquidity and funding liquidity", Review of Financial Studies). Forced selling
shows up as a fall in price **together with** a fall in open interest, since the positions are closed, not opened. If
that selling pushed the price below what buyers think it is worth, the price should recover over the next one to three
days. A fall with steady or rising open interest is new selling by choice and should not recover in the same way.

Closest rounds: C2 bought Bitcoin after a daily fall of more than 5%, without open interest; C10 bought weekly losers
across spot coins. Neither shaped the numbers below. They are set by round values (two standard deviations, four hours,
thirty days, twenty coins), not by any look at returns. No rule here was chosen from anything seen in 2023 to 2026.

## Data

Binance's public files (`data.binance.vision`, allowed by Ishaan):

- **metrics** (daily files, 5-minute rows): `sum_open_interest`, in coins, not dollars, because dollar open interest
  falls with the price by itself. They start on 1 September 2020 for Bitcoin and 1 December 2021 for other coins;
- hourly and daily candles and settled funding rates of every USDT-margined perpetual, delisted contracts kept, read as
  in C14 to C17.

## The idea (crypto idea 33), fixed now

Times are UTC. P(h) is the close of the hourly candle that ends at hour h. O(h) is the open interest on the latest
metrics row stamped after h − 10 minutes and not later than h; zero or absent values are missing.

1. **Universe, set once a day** at 00:00 from daily candles up to the day before: C17's eligible perpetuals (90 days of
   candles, not a stablecoin, fiat or leveraged token, not pegged) whose metrics files started at least 31 days
   earlier; the 20 with the largest median daily quote volume over the last 30 days. Before 2022 that is Bitcoin alone.
2. **Four-hour moves:** r(h) = ln P(h) / P(h − 4) and o(h) = ln O(h) / O(h − 4). Each is divided by its own standard
   deviation over the 720 hourly values ending at h − 4 (at least 600 present), giving zr and zo.
3. **Flush:** a universe coin at hour h with zr ≤ −2 **and** zo ≤ −2.
4. **Trade (rule 1 of [`../METHOD.md`](../METHOD.md), on hourly bars):** the flush is read at hour h, when its rows are
   already published, and bought a full bar later at P(h + 1). It is sold at P(h + 1 + H). While a coin is held, new
   flushes in it are ignored; the next one counts from the hour of the sale on. If a contract stops trading while
   held, it is sold at its last close.
5. **Size:** 1/n of capital, n being the number of coins in that day's universe, so the book is never more than fully
   invested by its entries. The number of coins is not changed while held. No interest on idle cash.
6. **P&L:** each hour, size × (P(h) − P(h − 1)) / entry price, less size × funding rate at every settlement after the
   purchase and up to the sale (longs pay positive funding). Hours are summed into UTC days, days compounded to months.

**Grid (one idea, two settings):** H = 24 or 72 hours. The setting with the best fit Sharpe among those that qualify is
frozen; if none qualifies, nothing is tested.

## Costs

0.07% of size on each purchase and each sale (0.05% fee plus 0.02% slippage), as C14.

## What rules it out

- **Data check (before any fit):** fewer than 100 flush trades on the fit at either setting, or a universe coin-hour
  coverage (both z-scores present) below 95% on the fit.
- **No gap against plain falls:** the same trades made after falls **without** a flush (zr ≤ −2 and zo > −2, same
  universe, timing and overlap rule). If the mean return per flush trade is not above the mean per plain-fall trade on
  the fit, the setting does not qualify whatever its t, because open interest then adds nothing and the idea is C2
  again. The gap's t, with trades clustered by entry day, is reported.
- The usual fit rule: Newey-West t of at least 2 and more than half the calendar years up, after costs.

## Reported beside (not judged)

Before costs; price and funding parts; number of trades, share of hours invested; trades' mean return less the Bitcoin
perpetual's over the same hours; beta to the Bitcoin perpetual and the return beyond it; Bitcoin alone and other coins
alone; 30% tax on positive months. If a test is run: twice the costs, the two halves, and buying one hour later still.

## Windows and the bar

Metrics start in September 2020, so the fit is **1 October 2020 to 31 December 2022** (27 months, the first 30 days
give the first standard deviations) and the one test is **1 January 2023 to 30 November 2026**, C14's test window. The
fit leans on 2022, the only year with coins other than Bitcoin; that is a known weakness.

Crypto idea 33; the bar is **0.05 / 33 = 0.00152**, with the 6-month block bootstrap and the 1.5-times-costs check
(rule 4). Before anything is called a pass it is also checked for look-ahead, fills a real order could not get, plain
market exposure and doubled costs.

## Result (24 December 2026)

The data check passed (99.7% coverage; 375 flush trades at 24 hours, 315 at 72). **Neither setting qualified on the
fit, so nothing was tested.** Holding 24 hours made 11.3% a year after costs (t 0.63, 2 of 3 years up) and 72 hours
lost 1.9% (t −0.07). Open interest added nothing: a flush trade lost 0.5% on average over 24 hours against 0.4% after a
plain fall, and 2.9% against 1.0% over 72 hours. Bitcoin alone made money (17% and 19% a year) from 51 trades at 24
hours; the other coins, all in 2022, lost.
