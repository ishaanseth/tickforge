# Crypto round C19 plan: dated-futures cash-and-carry, held to expiry

Written and committed before any price, basis or return of this idea was computed and before the data check. The only
things looked at so far are the names of the coin-margined (COIN-M) contracts in Binance's public file listing
(`data.binance.vision`, allowed by Ishaan for this round) and which months their files cover. Same method as C1 to C18
([`METHOD.md`](METHOD.md)), with the windows, costs and bar set below.

## Where the idea comes from (rule 3)

From fresh research on 25 December 2026. A dated future that trades above the spot price can be sold against a spot
purchase and held to its settlement, which fixes the difference (the basis) at entry; the size of this premium in
crypto, and that it is mostly a reward for tying up capital rather than a forecast, is documented by Schmeling, Schrimpf
and Todorov (2023, "Crypto carry", BIS working paper 1087). Round C13 bet on the **floating** funding of perpetuals with
weekly rebalances; it never reached a test, so no test year was seen for it, and nothing in this plan was chosen from
anything seen in 2023 to 2026. The hurdles below are round numbers, not fitted.

## Data

From `data.binance.vision`, cached in `data/crypto/binance_cm/` (outside git):

- daily candles of every COIN-M quarterly contract (`futures/cm`, e.g. `BTCUSD_201225`) of the nine coins below, and
  hourly candles for the month each contract expires;
- daily and hourly COIN-M index-price candles (`indexPriceKlines`, the US-dollar index each contract settles to) for
  the same coins.

**Universe, fixed now:** BTC, ETH, XRP, BNB, LINK, ADA, LTC, DOT, BCH (the coins whose COIN-M quarterlies were listed
before the fit ends and kept being listed for at least two years). A coin is skipped for a quarter in which Binance
lists no new contract for it.

## The idea (crypto idea 34), fixed now

Times are UTC; a day's close is the close of its daily candle (00:00 the next day). Contracts expire at 08:00 on their
expiry date and settle to the index.

1. **Tranches.** All universe contracts with the same expiry date form one tranche. Its signal day t is the day of the
   5th daily candle of the earliest-listed contract of that expiry. A coin takes part if its contract of that expiry
   has at least 3 daily candles by day t, it is then the latest-expiring listed contract of that coin (the "next
   quarter"), and at least 60 days remain to expiry at the entry close.
2. **Signal at the close of day t:** annualised basis b = (F_t / I_t − 1) × 365 / D_t, F the contract's close, I the
   index close, D_t the days from that close to 08:00 on the expiry date.
3. **Enter at the close of day t + 1** if b − c > h, where c = 0.74% × 365 / D_t is the round-trip cost annualised:
   buy the coin worth 1 US dollar at the index close I_0, and short inverse contracts of 1 dollar face value at the
   contract's close F_0. Otherwise that coin's slot in the tranche stays in cash at 0.
4. **Hold to settlement.** The USD value of one position each day is
   v = I_d × (1 / I_0 + 1 / F_d − 1 / F_0),
   the coin held plus the coin profit or loss of the short inverse contract, both valued at the index. On the expiry
   day F and I are both the index's hourly close at 08:00 (the settlement price, the index average over the last half
   hour, is proxied by it), so v = I_T / I_0 + 1 − I_T / F_0: the basis earned is fixed in coin at entry and its dollar
   value moves with I_T / I_0 (the inverse contract's convexity, modelled exactly here). The coin is sold at the same
   index price.
5. **Sizes.** Each coin taking part in a tranche gets 1/k of the tranche, k the number of coins taking part (entered or
   not). Two tranches are live at once (the quarterlies run about six months and a new one lists each quarter), so
   each tranche is half of the book: book daily return = Σ over live tranches of ½ × the tranche's daily return, the
   tranche's return being the value-weighted return of its positions (buy and hold within the tranche). A tranche with
   no entered coin is cash.
6. Daily returns are compounded into months.

**Grid (one idea, three settings):** h = 0%, 5% or 10% a year. The setting with the best fit Sharpe among those that
qualify is frozen; if none qualifies, nothing is tested.

## Costs (Indian resident)

Spot 0.3% a side, futures 0.07% a side: 0.37% of the position on entry (charged on the entry day) and 0.37% of its value
at settlement (spot sale plus the settlement fee), 0.74% a round trip. Margin is the coin itself (a coin-margined short
against the coin held cannot be liquidated by the price), so no extra capital is counted. No interest on idle cash.

## Data check (before any fit; if it fails, the round stops and is still counted)

- at least 8 fit positions that could be taken (coin and expiry pairs taking part, entry close in the fit), whatever
  the hurdle, each with a contract close and an index close on at least 95% of its days from signal to expiry; and
- on at least 90% of the contracts expiring in the fit, the contract's last hourly close before 08:00 on its expiry day
  is within 0.5% of the index's hourly close at the same hour.

## Fit rule

Newey-West t of at least 2 (6 lags) and more than half the calendar years up, after costs.

## Windows and the bar

**Fit 1 June 2020 to 31 December 2022; one test on 1 January 2023 to 30 November 2026** (the perpetual split already
used by C13). Months before the first entry count as cash. Crypto ideas 34 to 37 are assigned in this batch (rounds C19
to C22), so the bar is **0.05 / 37 = 0.00135**, with the 6-month block bootstrap and the 1.5-times-costs check (rule 4).

## Reported beside (not judged)

Before costs; the number of tranches and positions taken; the share of days invested; the mean annualised basis at entry
and the mean locked-in return per position; Bitcoin alone (same rules, k = 1); the gap between Binance's own spot close
and the index on entry days. **Indian tax:** 30% of each position's gain after costs at settlement, no relief for
losing positions; 1% TDS on each spot sale, shown once recovered at the year's end (no effect on returns) and once as
lost (the worst case). If a test is run: twice the costs and the two halves of the test.

## Outcome (data check, 25 December 2026): failed, nothing fitted

[`../../results/crypto/C19/data_check.json`](../../results/crypto/C19/data_check.json). Enough positions: 78 could be
taken in the fit, all with clean daily closes. But on only 53 of the 85 coin-margined contracts expiring in the fit
(62%; the rule asks 90%) was the contract's last hourly close (its settlement price, which the files repeat flat after
delivery) within 0.5% of the index's hourly close at 08:00; 71 of 85 were within 1%, and the worst was DOTUSD_210625 at
7.5%. The settlement is an average over the last half hour, so a single hourly index print does not pin it down, and the
hedge's value at expiry cannot be modelled to the accuracy the plan asked for with these files. As the plan says, the
round stops here; no basis, return or P&L was computed. Crypto idea 34 stays counted.
