# Crypto round C12 plan: cash-and-carry funding harvest on Binance perpetuals

Written and committed before any funding rate or perpetual price was looked at and before any return was computed.
Same method as C1 to C11 ([`METHOD.md`](METHOD.md)) except where this plan says otherwise: this book is market neutral
(long spot, short perpetual), so it is the first crypto round with a short leg, and its costs and windows differ, as set
out below.

## Where the idea comes from

Crypto idea 27, ranked first for crypto in [`../IDEA_METHODS.md`](../IDEA_METHODS.md) (section 2.3): traders who want
leverage hold long perpetual futures and pay funding to the shorts every few hours. Holding the coin and shorting the
perpetual against it collects that funding with little exposure to the coin's price (Schmeling, Schrimpf and Todorov,
"Crypto carry", BIS working paper 1087; He, Manela, Ross and von Wachter, arXiv 2212.06888). Warnings from the same
page: carry fell sharply after Binance's July 2021 leverage cut, Bitcoin carry was reported negative in 2025, and an
independent 2023 to 2026 replication of a funding factor on 30 Binance perpetuals found a net Sharpe of only 0.39.

## Data

Binance's public monthly files (`data.binance.vision`, allowed by Ishaan), via
[`../../scripts/crypto/binance_um.py`](../../scripts/crypto/binance_um.py):

- **Perpetuals:** for every USDT-margined perpetual whose name ends in USDT (delisted symbols included; dated contracts
  left out), the settled funding rates (`fundingRate`) and daily candles (`klines/1d`), each day's bar from 00:00 UTC.
- **Spot:** the Binance spot daily closes of round C6 (`data/crypto/binance/daily.npz`, read with `c6.panel()`).

A perpetual's spot pair is the spot USDT pair of the same name; if there is none and the name starts with 1000000 or
1000 (contracts quoted per 1,000 or 1,000,000 coins, such as 1000PEPEUSDT), the spot pair of the name without that
prefix. Returns do not depend on that scale. A coin without a spot pair is not eligible.

## The idea (crypto idea 27)

Each Sunday close t (UTC), using data up to that close only:

1. **Eligible perpetuals:** at least 90 days of perpetual candles up to t, a perpetual close and a spot close on day t,
   a spot pair, not a stablecoin, fiat or leveraged token (C6's `excluded` rule on the name) and not pegged (C6's rule:
   the perpetual's 30-day close range within 2% of 1).
2. **Universe:** the 30 eligible perpetuals with the largest median daily quote volume of the perpetual over the last
   30 days.
3. **Trailing funding:** for each, the sum of funding rates settled in the 30 days before the Sunday close (settlement
   time strictly before 00:00 UTC on Monday and at or after 30 days earlier), annualised by 365 / 30.
4. **Book:** every coin in the universe whose trailing funding exceeds the hurdle H is held, equal weight, as long spot
   plus short perpetual of equal notional; if none qualify, cash. Traded at Monday's close (t + 1), held over days
   t + 2 to t + 8, as in C6.

**P&L per day d, per coin held with weight w:** w × (spot return − perpetual return + funding settled during day d on
the short perpetual). Positive funding is received by the short. Funding settled during day d means settlement times
after 00:00 UTC of day d and up to 00:00 UTC of day d + 1 (the interval that day's close-to-close return covers;
settlement times are rounded to the nearest minute first). If either leg lacks a close on a day (a delisting or a gap),
that coin earns nothing that day, and if it stops trading while held, it stays at zero until the next Sunday. Weights
are treated as fixed within each day, as in earlier rounds, which ignores the small drift between the two legs within
a week.

**Capital and returns:** per unit of gross notional of one leg, so capital equals the spot leg (the short perpetual's
margin is assumed covered by the spot holding, as on a portfolio-margin account; no interest is earned on cash).

**Grid:** H in {10%, 20%, 30%} a year. The setting is chosen on the fit by the best Sharpe among the settings that
qualify; if none qualifies, nothing is tested. The three settings together count as one idea.

## Costs

Each side, on each leg's change in weight: **spot 0.3%** (an Indian exchange's 0.25% fee plus 0.05% slippage, as
[`METHOD.md`](METHOD.md)) and **perpetual 0.07%** (0.05% fee plus 0.02% slippage, typical of Indian crypto derivatives
exchanges). Opening and closing one coin's pair therefore costs 0.74% of its weight. Costs are charged on Monday's
return, as in C6.

## Reported beside (not judged)

Returns before costs; the funding part and the basis part (spot minus perpetual return) separately; the average number
of coins held and the share of weeks invested; turnover; a Bitcoin-only version (BTCUSDT cash-and-carry when its own
trailing funding exceeds H). **Indian-tax view, kept simple:** 30% of each positive weekly result, with no relief for
losing weeks, compounded into months. It ignores TDS and the separate treatment of derivatives income, and is only a
rough guide.

## Data check (before any fit)

On at least 90% of fit Sundays: BTCUSDT has a perpetual close on that Sunday and at least one funding rate settled in
the trailing 30 days, and at least 15 eligible perpetuals with a spot pair (rule 1 above) exist. If the check fails,
nothing is fitted.

## Windows and the bar

Binance's USDT perpetuals start in September 2019 (most in 2020 or later), so the usual crypto split (fit 2015 to 2020,
test 2021 to November 2026) is impossible. This round **fits on 1 January 2020 to 31 December 2022 and tests once on
1 January 2023 to 30 November 2026**. Qualify on the fit with a Newey-West t of at least 2 and more than half the
calendar years (2020, 2021, 2022) up.

Three crypto ideas (27 to 29) are assigned in this batch, so the bar is **0.05 / 29 = 0.00172**, with the 6-month block
bootstrap and the 1.5-times-costs check (rule 4).
