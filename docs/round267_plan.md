# Round 267 plan: the last half hour follows the day's move when option dealers are short gamma

Written and committed before any return was computed. Same data and split as rounds 262 to 265
([`round262_plan.md`](round262_plan.md)): Hugging Face 1-minute Nifty index and weekly option bars (with each bar's
open interest), fit June 2021 to December 2023, one test January 2024 to June 2026. Follows [`METHOD.md`](METHOD.md).
The only things looked at so far are the files' layout and how many strikes within 5% of spot carry a bar before
15:00 on three sample days (all or nearly all of the 50-point grid).

## Where the idea comes from (METHOD rule 3)

Baltussen, Da, Lammers and Martens (2021, "Hedging demand and market intraday momentum", Journal of Financial
Economics) find that the last half hour of the trading day moves with the rest of the day across 60 futures markets,
and that the effect is concentrated on days when option dealers are net short gamma: to stay hedged they must buy
after a rise and sell after a fall, and they do much of it near the close. The idea is ranked third for India in
[`IDEA_METHODS.md`](IDEA_METHODS.md). Its closest tested round is 261's idea 362 (Gao, Han, Li and Zhou's market
intraday momentum on Nifty futures, unconditional, January 2011 to February 2023 data); the unconditional version
here is close to it, and the gamma condition is new. Nothing in rounds 261 to 266's test results shaped this rule.

**Who pays whom.** Hedgers who are short gamma pay for liquidity near the close; a trader who goes with the day's move
before they finish earns part of their price impact. It survives because the hedging flow is forced and the window
is short and costly to trade.

**Screen (section 3).** The paper's conditional returns are a few basis points a day on the days traded; halved and
after an options round trip on two legs, the expected Sharpe is well below the bar's 1.5. It is run because it is the
playbook's top India idea the minute option data can test. Low odds, said in advance.

## The rule (India idea 371)

Each trading day d in the index file with a 9:20 bar and a 14:59 bar (index bars are stamped with their start
minute; the 14:59 bar closes at 15:00:00):

1. **Expiry.** The nearest weekly Nifty expiry on or after d (the first option file, in expiry order, that holds day
   d), as in round 262. On an expiry day that is the expiring contract.
2. **Signal time and spot.** The signal uses only bars up to and including 14:59. Spot S is the 14:59 index close.
   **Day's move** = S / (close of the 9:20 index bar) - 1.
3. **Gamma exposure.** For every contract of that expiry with strike K, |K / S - 1| <= 0.05, and a bar on day d at
   or before 14:59: its price and open interest are those of its last such bar. Implied volatility by Black-76 on
   spot as in round 265 (rate 6.5%, forward S e^{rT}, bisection on [0.0001, 5]), with T = (calendar days from d to
   the expiry + 30 minutes) / 365, the expiry at 15:30. If a contract's own price gives no volatility (outside the
   model's range), the volatility of the other contract at the same strike is used; if neither gives one, the
   contract is left out. Gamma = phi(d1) / (S sigma sqrt(T)), the same for calls and puts.
   **GEX** = sum over calls of OI x gamma x S^2 minus the same sum over puts (dealers long calls, short puts). GEX is
   **computable** when at least half the 50-point strikes within 5% of S have both their call and their put counted.
4. **Position.** Version "gex": if GEX < 0, go with the day's move (long if it is up, short if down); if GEX >= 0, or
   the move is exactly zero, flat. Version "always": go with the day's move every day (flat on a zero move). A day
   where GEX is not computable is flat under "gex" and still traded under "always".
5. **Trade.** A synthetic future of the same expiry at the at-the-money strike (the nearest 50 to S): long = buy
   the call and sell the put; short = the reverse. Entry at the close of each leg's first bar from 15:00 to 15:02
   (after the signal); exit at the close of each leg's last bar from 15:20 to 15:28 (the 15:28 bar if it is there).
   A day without both legs priced at entry and exit is not traded (and counts against the data check).
6. **Return** = synthetic P&L in index points after costs / the 15:00 index close (the 14:59 close if the 15:00 bar
   is missing), dated to day d; a flat day returns 0. A month's return compounds its days (round 3's `monthly`).

**Amendment before the fit** (with the code, before any return was computed): step 6 first said a month's return is
the sum of its days; `monthly` compounds them, and the plan now says so. The 15:00 fallback was added at the same time.

**Costs** per leg per side as `r262.leg_cost` (lot 75): STT 0.15% of the premium on each sale, stamp 0.003% on each
purchase, exchange and SEBI fees with GST, Rs 20 brokerage an order spread over a lot, slippage the larger of 1% of
the premium and 0.5 point. Four leg-sides a traded day. A gross fit (no costs) is saved beside the fit.

**Grid.** The version ("gex" or "always") is the only setting. It is chosen on the fit by best Sharpe among the
settings that qualify (Newey-West t of at least 2 and more than half the calendar years up); one counted idea.

**Reported beside the fit:** the share of fit days with GEX < 0 (if below 10% or above 90% of fit days, flagged as
the playbook asks: the condition would then barely differ from the unconditional rule, or barely trade), the same
for the test window, and the fit results split into expiry days and other days (a description, not a setting).

**Timing.** The task that set this round read the signal from bars up to 15:00 and traded at the 15:00 bar's close,
the same bar. To keep the trade strictly after the signal, as round 265 did, this plan reads the signal from bars up
to 14:59 and trades at the 15:00 bar's close. This is the only change to the round as set, made here before any
return was computed. Missing minutes inside the window are not a problem (no stops).

**Known limits.** A contract with no bar on day d before 15:00 is missing from GEX even if it has open interest; open
interest in minute data updates with a lag; the dealer sign convention is the standard assumption, not observed
positions.

## Data check (before any fit)

On at least 95% of the fit's trading days both at-the-money legs are priced at entry and exit and GEX is computable.

## The bar

India ideas 371 to 373 are assigned this batch; idea 371 is this round. **0.05 / 373 = 0.000134**, with the
6-month block bootstrap and the 1.5-times-costs check, on the 30-month test.
