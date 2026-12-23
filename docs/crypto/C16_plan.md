# Crypto round C16 plan: shorting new Binance perpetuals against Bitcoin (Miller 1977)

Written and committed before any return of this idea was computed and before the data check. Same method as C1 to C15
([`METHOD.md`](METHOD.md)) except where this plan says otherwise: the book is a short perpetual against a long Bitcoin
perpetual (perpetuals only, no spot leg), and its costs and windows differ, as set out below.

## Where the idea comes from

Crypto idea 31. Miller (1977, "Risk, uncertainty, and divergence of opinion", Journal of Finance): when an asset cannot
be shorted, its price reflects only the optimists, so it is overpriced; once shorting becomes possible the pessimists'
views enter and the price falls. For most coins the first easy way to short is Binance's USDT perpetual, so a new
perpetual is the moment shorting opens. Round C9 bought new Binance spot listings (long only) and lost; this round
takes the other side, and it does so through the perpetual itself, hedged against the market with Bitcoin. Nothing in
the test years shaped this specification; it was set from the idea list before any perpetual return of this round was
computed.

## Data

Binance's public monthly files (`data.binance.vision`, allowed by Ishaan), already on disk under
`data/crypto/binance_um/` and read with [`c12.py`](../../scripts/crypto/c12.py)'s `perp_panel` and `funding_arrays`:
for every USDT-margined perpetual whose name ends in USDT (930 contracts with candles, delisted ones kept, dated
contracts left out), daily candles (close and quote volume, each day's bar from 00:00 UTC, panel from 1 January
2020) and every settled funding rate with its time (rounded to the nearest minute).

## The idea (crypto idea 31)

1. **Listing day t:** a perpetual's first day with a close on the panel.
2. **Excluded:** contracts with a close on the panel's first day (1 January 2020: they listed before the files start,
   so their listing day is unknown); stablecoins, fiat and leveraged tokens (C6's `excluded` rule on the name); and
   renames by scale: a contract whose name starts with `1000000`, `1000` or `1M` and whose name without that prefix is
   a perpetual whose listing day is on or before this one's (for example a `1000X` contract relaunching an existing
   `X` contract). Every other contract, renamed or not, counts as a new perpetual (see the limits below).
3. **Entry (rule 1 of [`../METHOD.md`](../METHOD.md)):** the listing is known at day t's close; the trade is at the
   close of day t + 1. An event needs a close of the new perpetual on day t + 1; otherwise it is skipped.
4. **Holding:** short the new perpetual and long BTCUSDT perpetual at equal notional over days t + 2 to t + 1 + D (D
   daily returns), closed at the close of day t + 1 + D.
5. **Sharing the book:** on each day d, the active events are those whose holding covers d and whose perpetual had a
   close on day d − 1 (so a contract that stops trading drops out at the next close; this is known when the weights
   for day d are set). With n active events, each new perpetual is held at weight −1/n and BTCUSDT at +1 (the Bitcoin
   legs of all events add up to one unit). With no active event the book is in cash. Weights are reset every close,
   so the book is rebalanced whenever an event starts or ends.
6. **P&L per day d:** sum over contracts of w × (perpetual return over day d − funding paid over day d), where the
   funding paid over day d is the sum of rates settled after 00:00 UTC of day d and up to 00:00 UTC of day d + 1
   (c12's `paid`). A short (w < 0) receives positive funding and pays negative funding; the Bitcoin long pays positive
   funding. A contract without a close on day d earns nothing that day.
7. **Capital and returns:** per unit of capital, each leg's notional equal to the capital (gross exposure twice the
   capital); margin is assumed covered by the capital, no interest earned.

**Grid (one idea, two settings):** D in {10, 30} days. The setting is chosen on the fit by the best Sharpe among the
settings that qualify; if none qualifies, nothing is tested.

## Costs

**0.07% a side** on each perpetual leg's change in weight (0.05% fee plus 0.02% slippage, typical of Indian crypto
derivatives exchanges), charged on the return of the trade day, as in C12 and C14. One event alone, opened and closed,
costs 4 × 0.07% = 0.28% of capital.

## Reported beside (not judged)

- Returns before costs; the **price part** (sum of w × perpetual return) and the **funding part** (minus sum of w ×
  funding paid) separately; the short side and the Bitcoin side separately; number of events, average number of
  active events, share of days invested, turnover; twice the costs and the two halves of the test, if a test is run.
- **Indian-tax view, kept simple:** 30% of each positive month taken away, with no relief for losing months. It ignores
  TDS, the split between derivatives income and other income, and set-off rules, and is only a rough guide.
- **Coins only:** from late 2025 Binance listed perpetuals on gold, shares, share ETFs, commodities and currencies,
  which can already be shorted elsewhere, so Miller's argument does not apply to them; there are also index contracts
  (BTCDOM, DEFI, FOOTBALL, BLUEBIRD). The data carry no field that marks a contract's underlying, so a version of the
  book is reported that leaves out the four index contracts and every contract whose median quote volume on Saturdays
  and Sundays is below 40% of its median on weekdays (over its whole life on the panel; markets that close at weekends
  trade thinly then). That rule looks at each contract's whole life, so it is **not point in time** and this version
  is a description only, never judged.

## Data check (before any fit)

At least 40 events (rules 1 to 3) with listing day in the fit window, and BTCUSDT closes on at least 99% of fit days.
If the check fails, nothing is fitted.

## Limits known in advance

- Renames that are not by scale (for example a token migrated to a new ticker) count as new perpetuals; so do
  relistings under a new name. A contract delisted and relisted under the same name counts once, at its first candle.
- Contracts that listed before January 2020 cannot be dated and are left out.
- A short on a newly listed contract can face high and fast-moving funding and squeezes; the daily data cannot show
  intraday liquidations, and the book is assumed never to be stopped out.

## Windows and the bar

Binance's USDT perpetual files start in January 2020 and few contracts existed before mid-2020 (C12's check), so the
usual crypto split (fit 2015 to 2020, test 2021 to November 2026) is impossible. This round **fits on 1 June 2020 to
31 December 2022 and tests once on 1 January 2023 to 30 November 2026**. Qualify on the fit with a Newey-West t of at
least 2 and more than half the calendar years (2020 from June, 2021, 2022) up.

Crypto ideas 31 and 32 are assigned in this batch, so the count is 32 and the bar is **0.05 / 32 = 0.00156**, with the
6-month block bootstrap and the 1.5-times-costs check (rule 4).
