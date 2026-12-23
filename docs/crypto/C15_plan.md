# Crypto round C15 plan: funding crowding as a crash filter on Bitcoin

Written and committed before any return was computed and before the funding rates were looked at for this round.
Same method as C1 to C14 ([`METHOD.md`](METHOD.md)) except for the windows, set out below.

## Where the idea comes from

Crypto idea 30, ranked fourth for crypto in [`../IDEA_METHODS.md`](../IDEA_METHODS.md): when traders crowd into
leveraged long perpetuals, the funding rate they pay to shorts rises, and crowded longs are what a sharp fall
liquidates. A filter that steps out of Bitcoin while funding is unusually high for its own recent history may miss
some of those falls. The same page warns of a regime change after Binance's July 2021 leverage cut; the trailing
365-day percentile below is meant to adapt to such shifts rather than to fix one level for all years.

This idea stands alone. It is **not** stacked on C1's 50-day rule or on any other price filter (rule 3: C1's filters
have been seen on the test years).

## Data

- **Bitcoin spot:** Yahoo's daily closes (`BTC-USD`, each day's bar from 00:00 UTC), read with `c1.closes()`, as C1.
- **Funding:** the settled funding rates of Binance's BTCUSDT USDT-margined perpetual
  (`data/crypto/binance_um/funding.npz`, downloaded for C12), placed on days with C12's `funding_arrays` (settlement
  times rounded to the nearest minute). Only the `known` sums and counts are used: a rate settled at or after 00:00 UTC
  of day d and before 00:00 UTC of day d + 1 is known at day d's close. A rate settled at exactly 00:00 UTC of d + 1
  counts only from day d + 1.

## The idea (crypto idea 30)

At the close of each day t (UTC), from settled rates known then:

1. **7-day mean funding** F(t): the mean of the BTCUSDT funding rates settled from 00:00 UTC of day t − 6 up to (not
   including) 00:00 UTC of day t + 1, i.e. the sum of `known` over days t − 6 .. t divided by the number of rates.
   F(t) is missing if fewer than 15 rates settled in those 7 days (21 are expected at one every 8 hours).
2. **Threshold** Q(t): the P-th percentile (numpy's default linear interpolation) of the non-missing F values over days
   t − 364 .. t (day t included). Before 365 days of F exist, all non-missing F from the first one to day t are used;
   Q(t) is missing while fewer than 90 values exist.
3. **Signal:** 1 (hold Bitcoin) if F(t) < Q(t), 0 (cash) if F(t) ≥ Q(t); missing (treated as cash) if either is
   missing.
4. **Rule 1 timing as C1:** the signal of day t is traded at the close of day t + 1, so the holding over day t + 2's
   return is the signal of day t (`c1.position`).

The funding signal is computed on a full calendar from the first BTCUSDT settlement and then placed on Yahoo's days by
date. **Grid:** P in {80th, 90th}. The setting is chosen on the fit by the best Sharpe among the settings that qualify;
if none qualifies, nothing is tested. The two settings together count as one idea.

## Costs and tax (as C1)

A day's return is the position times Bitcoin's close-to-close return; each change of position pays 0.3% (an Indian
exchange's 0.25% fee plus 0.05% slippage), charged on the day of the close where it happens (`c1.daily`). Cash earns
nothing. Indian tax is reported beside with `c1.after_tax`: 30% of each round trip's gain with no loss relief, and 1%
TDS on each sale, once recovered at the year's end and once lost.

## Reported beside (not judged)

Returns before costs; Bitcoin buy-and-hold over the same window; the share of days held; the number of round trips a
year.

## Data check (before any fit)

- BTCUSDT has at least one settled funding rate on at least 99% of the calendar days of the fit window, and
- Yahoo has a BTC-USD close on at least 99% of the calendar days of the fit window and of the test window.

The share of test days with a settled BTCUSDT rate and the first settlement date are reported as descriptions. If the
check fails, nothing is fitted.

## Windows and the bar

BTCUSDT funding starts in September 2019, so the usual crypto split (fit 2015 to 2020, test 2021 to November 2026) is
impossible: the 7-day mean needs a week of rates and the threshold at least 90 days of 7-day means, which first exist in
December 2019. As in C12, this round **fits on 1 January 2020 to 31 December 2022 and tests once on 1 January 2023 to
30 November 2026**. Qualify on the fit with a Newey-West t of at least 2 and more than half the calendar years (2020,
2021, 2022) up.

This is crypto idea 30, so the bar is **0.05 / 30 = 0.00167**, with the 6-month block bootstrap and the
1.5-times-costs check (rule 4).

## Amendment 1 (after the data check, before any return was computed)

The funding file on disk (`data/crypto/binance_um/funding.npz`, downloaded for C12) starts on **1 January 2020**, not in
September 2019: C12's download began with the January 2020 monthly file, and this round downloads nothing. With the
rules above unchanged, the first 7-day mean exists on 7 January 2020 and the first threshold (90 values) on
**5 April 2020**, so the book is in cash, by rule 3's "missing means cash", from 1 January to 6 April 2020. The fit
window stays 1 January 2020 to 31 December 2022 as assigned; those three months in cash count in the fit (year 2020
included). Buy-and-hold is still reported over the whole window. Nothing else changes.
