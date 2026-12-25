# Crypto round C20 plan: quarterly-versus-perpetual calendar spread, held to expiry

Written and committed before any price, basis, funding level or return of this idea was computed and before the data
check. The only things looked at so far are the names of the quarterly contracts in Binance's public file listing
(`data.binance.vision`, allowed by Ishaan for this round) and which months their files cover. Same method as C1 to C18
([`METHOD.md`](METHOD.md)), with C14's perpetual-futures costs and funding accounting, except where this plan says
otherwise. Written alongside C19 ([`C19_plan.md`](C19_plan.md)), which shares its tranche rules.

## Where the idea comes from (rule 3)

From fresh research on 25 December 2026. A dated future fixes its premium over spot at entry, while a perpetual's
funding floats. When the quarterly's premium is richer than the funding the perpetual has recently cost, selling the
quarterly and buying the perpetual earns the gap if funding does not rise to meet it before expiry (the term structure
of crypto carry, Schmeling, Schrimpf and Todorov, 2023, "Crypto carry", BIS working paper 1087). Round C13 bet on the
**floating** funding alone with weekly rebalances and never reached a test, so no test year was seen for it; nothing in
this plan was chosen from anything seen in 2023 to 2026. Only one direction is traded, fixed now: short the quarterly,
long the perpetual. The hurdles are round numbers, not fitted.

## Data

From `data.binance.vision`, cached in `data/crypto/binance_cm/` (outside git): daily candles of the quarterly contracts
below (and hourly candles for each contract's expiry month), and daily and hourly COIN-M index-price candles. Already on
disk: daily candles and settled funding of every USDT-margined perpetual (`data/crypto/binance_um/`, as in C12 to C18).

**Universe, fixed now:** BTC, ETH, XRP, BNB, LINK, ADA, LTC, DOT, BCH, as in C19. The perpetual leg is the coin's USDT
perpetual (`BTCUSDT`, ...), which must have at least 30 days of settled funding at the signal.

**Which quarterly:** the USDT-margined quarterly (`BTCUSDT_210326`, ...) when Binance lists one for that coin and
expiry (in the listing, Bitcoin and Ether only, from the March 2021 expiry); otherwise the COIN-M inverse quarterly
(`BTCUSD_201225`, ...) with the inverse adjustment below. Each result says how many positions used which.

## The idea (crypto idea 35), fixed now

Times are UTC; a day's close is the close of its daily candle (00:00 the next day). Quarterlies expire at 08:00 on their
expiry date.

1. **Tranches**, as C19: contracts with the same expiry date form one tranche; its signal day t is the day of the 5th
   daily candle of the earliest-listed chosen contract of that expiry; a coin takes part if its chosen contract has at
   least 3 daily candles by day t, is then that coin's latest-expiring listed contract of its kind, at least 60 days
   remain to expiry at the entry close, and its perpetual has a close and 30 days of funding.
2. **Signal at the close of day t:** s = (F_t / P_t − 1) × 365 / D_t − f_t, with F the quarterly's close, P the
   perpetual's close (the leg actually traded), D_t the days from that close to 08:00 on the expiry date, and f_t the
   perpetual's funding settled in the 30 days before that close, annualised by 365 / 30 (C12's trailing funding).
3. **Enter at the close of day t + 1** if s > h: short the quarterly and buy the perpetual, 1 US dollar of each.
   Otherwise the coin's slot stays in cash at 0.
4. **Hold to expiry:** both legs are closed at the last daily close before delivery (00:00 on the expiry date, eight
   hours before it), so neither leg is ever open alone. Profit per position, as a share of the 1 dollar:
   - perpetual leg: P_d / P_0 − 1, less funding paid: each settlement's rate times the leg's value at the previous close
     (longs pay positive funding, receive negative);
   - USDT quarterly leg: 1 − F_d / F_0;
   - COIN-M leg (inverse adjustment): the short of inverse contracts of 1 dollar face earns 1 / F_d − 1 / F_0 in coin,
     valued at the day's index close: I_d × (1 / F_d − 1 / F_0). At settlement this equals 1 − I_T / F_0, the linear
     short of 1 / F_0 coins. Margin for both legs is not modelled, as in C12 to C18.
5. **Sizes**, as C19: each coin taking part gets 1/k of its tranche; two tranches are live at once, each half the book;
   book daily return = Σ ½ × tranche daily return, the tranche's return being the value-weighted return of its
   positions, each position's value being 1 plus its profit so far.
6. Daily returns are compounded into months.

**Grid (one idea, three settings):** h = 0%, 5% or 10% a year. The setting with the best fit Sharpe among those that
qualify is frozen; if none qualifies, nothing is tested.

## Costs (Indian resident)

Futures only, 0.07% a side on each leg: 0.14% of the position on entry and 0.14% on exit, 0.28% a round trip.

## Data check (before any fit; if it fails, the round stops and is still counted)

- at least 8 fit positions that could be taken (coin and expiry pairs taking part, entry close in the fit), whatever
  the hurdle, each with closes on both legs (and the index, for COIN-M) on at least 95% of its days; and
- on at least 90% of the chosen contracts expiring in the fit, the contract's last hourly close before 08:00 on its
  expiry day is within 0.5% of the COIN-M index's hourly close at the same hour.

## Fit rule

Newey-West t of at least 2 (6 lags) and more than half the calendar years up, after costs.

## Windows and the bar

**Fit 1 June 2020 to 31 December 2022; one test on 1 January 2023 to 30 November 2026** (C13's split). Months before the
first entry count as cash. Crypto ideas 34 to 37 are assigned in this batch, so the bar is **0.05 / 37 = 0.00135**,
with the 6-month block bootstrap and the 1.5-times-costs check (rule 4).

## Reported beside (not judged)

Before costs; the number of tranches and positions; positions using USDT and COIN-M quarterlies; the share of days
invested; the basis part (quarterly against perpetual) and the funding part separately; Bitcoin alone. **Indian tax:**
30% of each position's gain after costs at exit, no relief for losing positions; 1% TDS on each sale (the quarterly's
opening short and the perpetual's closing sale), shown once recovered and once lost. If a test is run: twice the costs
and the two halves of the test.

## Outcome (data check, 25 December 2026): failed, nothing fitted

[`../../results/crypto/C20/data_check.json`](../../results/crypto/C20/data_check.json). Enough positions: 60 could be
taken in the fit, all with clean daily closes on both legs (all on coin-margined quarterlies: the USDT-margined
quarterlies of Bitcoin and Ether listed too late before each signal day to take part in a fit tranche). But on only 52
of the 85 chosen contracts expiring in the fit (61%; the rule asks 90%) was the contract's last hourly close within 0.5%
of the coin-margined index's hourly close at 08:00; 73 of 85 were within 1%. This round closes both legs eight hours
before delivery, so the settlement gap would not have entered its P&L, but the check was fixed in the plan and is
applied as written: the round stops here; no premium, funding level, return or P&L was computed. Crypto idea 35 stays
counted.
