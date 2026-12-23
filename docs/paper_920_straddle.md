# Paper-trading the Nifty expiry-day 9:20 straddle

This is round 262's frozen rule written out so it can be followed by hand, on paper, in Kite. **It did not pass the
search's bar** (see the README's round 262 section): it earned on January 2024 to June 2026 data it never saw
(p 0.003, every year up), but after 365 tests the bar is p below 0.000137, and its gain shrank after 2024. A paper
record is how to find out whether it still works with real quotes and real fills. Nothing here places an order.

## The rule, step by step

**Which days.** Only the day the current weekly Nifty contract expires. That was Thursday until August 2025 and has been
Tuesday since September 2025; when a holiday falls on it, the expiry moves to the trading day before. Kite's option
chain shows the nearest expiry date: trade only when it is today.

**1. At 9:20, find the strike.**
- Read the Nifty 50 spot index (not the future) at 9:20.
- Round it to the nearest 50. That is the at-the-money strike. Example: spot 24,137 gives 24,150; 24,124 gives 24,100.

**2. At 9:20, sell the straddle.**
- Sell 1 lot of that strike's call (CE) and 1 lot of its put (PE), both of today's expiry.
- Note each leg's fill price. On paper, use the price you could actually sell at: the bid, not the last traded price.
- Never enter in the 9:00 to 9:15 pre-open, and not at 9:15 itself.

**3. Right away, set one stop on each leg.**
- Each leg's stop is its own sell price times 1.5 (50% above it). Example: call sold at 60, stop at 90; put sold at 70,
  stop at 105.
- The legs are separate. If one stop is hit, buy back that leg only and keep the other one running.
- In Kite this is a stop-loss buy order (SL or SL-M) on each leg, or a GTT. On paper: the leg is out at its stop price,
  or at the first price after it if the option jumps past it.

**4. At 15:15, close whatever is still open.**
- Buy back any leg that has not been stopped, at the ask (the price you could buy at).
- Do not hold into the 15:30 expiry.

**5. Write it down** (a line in a sheet each expiry):

```
date, spot_920, strike, ce_sell, pe_sell, ce_exit, ce_exit_time, ce_stopped, pe_exit, pe_exit_time, pe_stopped, points, rupees_after_charges
```

Points = (ce_sell − ce_exit) + (pe_sell − pe_exit). Rupees = points × lot size − the charges Kite's contract note shows.

## Sizing

- One lot per leg: one call lot and one put lot. The backtest assumed a lot of 75; use the lot size Kite shows for the
  contract you trade.
- Selling a straddle needs margin. Kite's basket order screen shows the exact amount before you place anything; on
  expiry days SEBI adds an extra 2% margin to short index options, so it is higher than on other days.
- The risk is not capped by the stops: a gap or a fast move can fill a stop well past its price, and if both legs are
  stopped (about one expiry in four in the test years) both lose.

## What the backtest found (per lot of 75, after charges)

| | Fit: June 2021 to Dec 2023 | Test: Jan 2024 to June 2026 | Of which 2025 to June 2026 |
|:---|---:|---:|---:|
| Expiry days traded | 134 | 124 | 72 |
| Days that made money | 75% | 71% | 71% |
| Average profit, points | 6.5 | 9.7 | 5.3 |
| Median profit, points | 11.5 | 20.5 | 19.6 |
| Worst day, points | −82.4 | −120.8 | −120.8 |
| Best day, points | 132.8 | 183.5 | 183.5 |
| Average premium collected, points | 94.1 | 130.6 | 127.3 |
| Average charges and slippage, points | 3.8 | 4.4 | 4.4 |
| Days both legs were stopped | 19% | 27% | 26% |

At 75 a lot, 9.7 points is about Rs 730 an expiry after charges, and the worst day was about −Rs 9,060. Most days make a
little and a few lose a lot, so a paper record of a few months can look good or bad by chance alone; judge it on many
expiries.

**Charges assumed per leg, each side:** STT of 0.15% of the premium on the sale, stamp duty of 0.003% on the purchase,
exchange and SEBI fees with 18% GST, Rs 20 brokerage an order, and slippage of the larger of 1% of the premium and 0.5
point. Compare these with your contract notes.

**Where the backtest flatters it:** the minute data skip quiet minutes, so a stop touched inside a missing minute is
not seen; and fills are at the minute's close, not the bid or ask. A paper record with real bid and ask prices fixes
both.

## What changed after SEBI's November 2024 rules

SEBI's index-derivative measures took effect from 20 November 2024, with more in early 2025. The ones that bear on this
trade:

- **One weekly expiry per exchange.** NSE kept only the Nifty weekly; Bank Nifty and the other weeklies became monthly.
  Expiry-day option selling crowded into fewer contracts.
- **Bigger lots.** The minimum contract value went up, so the Nifty lot went up (to 75 then), raising the capital and
  the rupee swing per trade.
- **More margin on expiry day.** An extra 2% extreme-loss margin on short options expiring that day, and no calendar
  spread margin benefit on expiry day.
- **Premium collected upfront** from buyers, and intraday checks of position limits (2025).
- **Expiry day moved** from Thursday to Tuesday from September 2025 (an NSE change that came later).

In the backtest the gain was largest in 2024 (3.6% of notional) and much smaller in 2025 (0.7%) and the first half of
2026 (0.9%). The data cannot say how much of that is these rules and how much is chance, which is another reason to
paper-trade before risking money.

## Before trading real money

Paper-trade at least 40 to 50 expiries. Compare your average points and your worst days with the test column above.
If your fills are worse than the backtest's by more than a few points a day, the edge is gone after costs. Tax on F&O
profits in India is at slab rates as business income; a tax adviser can tell you what applies to you.
