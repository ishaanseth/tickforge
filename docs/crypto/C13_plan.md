# Crypto round C13 plan: cash-and-carry funding harvest, fit from June 2020

Written and committed before any return of this idea was computed. This round is round C12's idea
([`C12_plan.md`](C12_plan.md)) **unchanged in every rule**, run again with a later start to its fit window, and
**counted as a new crypto idea (idea 28)**.

## Why the start moved

Round C12 failed its data check and nothing was fitted
([`../../results/crypto/C12/data_check.json`](../../results/crypto/C12/data_check.json)): Binance's monthly perpetual
files start in January 2020 and most USDT perpetuals listed in January and February 2020, so the 90-day history rule
left fewer than 15 eligible perpetuals with a spot pair on every Sunday before 10 May 2020 (88.5% of fit Sundays had
15 or more; the rule asks 90%). The only things seen in C12 were those eligibility counts and the Bitcoin funding and
candle coverage. **No C12 return, funding level, basis or P&L was ever computed**, so moving the start to the first
month in which the universe exists cannot have been chosen from results. The start is the first of the month after the
first Sunday with 15 eligible perpetuals (10 May 2020), i.e. 1 June 2020. Because the idea was already counted once
(idea 27) and is now run again, it is counted again, which tightens the bar for every later crypto idea.

## The idea (crypto idea 28), unchanged from C12

Everything in C12's plan sections "Data", "The idea", "Costs" and "Data check" holds word for word:

- Eligible perpetuals: at least 90 days of perpetual candles, a perpetual and a spot close on the Sunday, a spot pair
  (with the 1000 / 1000000 prefix rule), not a stablecoin, fiat or leveraged token, not pegged.
- Universe: the 30 eligible perpetuals with the largest 30-day median perpetual quote volume.
- Trailing funding: sum of funding settled in the 30 days before the Sunday close, annualised by 365 / 30.
- Book: every universe coin with trailing funding above the hurdle H, equal weight, long spot plus short perpetual of
  equal notional; otherwise cash. Traded at Monday's close, held days t + 2 to t + 8.
- P&L: weight × (spot return − perpetual return + funding settled during the day on the short perpetual).
- Grid: H in {10%, 20%, 30%} a year, one idea; choose the best Sharpe among settings that qualify; none, no test.
- Costs each side on each leg's change in weight: spot 0.3%, perpetual 0.07%.
- Data check, on at least 90% of fit Sundays: BTCUSDT has a perpetual close and a funding rate in the trailing 30 days,
  and at least 15 eligible perpetuals with a spot pair exist. If it fails, nothing is fitted.

The code imports C12's functions (`scripts/crypto/c12.py` is not edited); only the windows, the idea count and the
output folder differ.

## Windows and the bar

**Fit 1 June 2020 to 31 December 2022; one test on 1 January 2023 to 30 November 2026.** Qualify on the fit with a
Newey-West t of at least 2 and more than half the calendar years up (2020 from June, 2021, 2022: at least 2 of 3).

Crypto ideas 28 to 30 are assigned in this batch, so the bar is **0.05 / 30 = 0.00167**, with the 6-month block
bootstrap and the 1.5-times-costs check (rule 4).

## Reported beside (not judged)

As in C12: returns before costs, the Bitcoin-only version, turnover and the Indian-tax view (30% of each positive
week, no relief for losing weeks, ignoring TDS). In addition, for every grid setting and the test: **the share of weeks
invested** (Sundays whose book holds at least one coin), **the average number of coins held** (over all held days and
over invested days only), and **the funding earned and the spot-minus-perpetual price drift (basis) separately**, each
as an annualised mean of monthly sums, before costs.
