# Round 265 plan: Nifty option skew and the next day's index move

Written and committed before any return was computed. Same data and split as rounds 262 to 264
([`round262_plan.md`](round262_plan.md)): Hugging Face 1-minute Nifty index and weekly option bars, fit June 2021 to
December 2023, one test January 2024 to June 2026. Follows [`METHOD.md`](METHOD.md).

## Where the idea comes from

Xing, Zhang and Zhao (2010, "What does the individual option volatility smirk tell us about future equity returns?",
Journal of Financial and Quantitative Analysis) found that shares whose out-of-the-money puts are priced at a steep
implied volatility premium to their at-the-money calls earn lower returns afterwards: informed traders buy puts first.
This round asks the same of the Nifty, on the next day, from the paper's reasoning alone. No earlier round on these
years used option skew, and nothing in rounds 262 to 264's results shaped it.

## The rule (India idea 369)

Each trading day t: a day in the index file with a 15:15 bar (ten of its 1,262 days have none, mostly Diwali
muhurat and special Saturday sessions; they are skipped, and a return spans them):

1. **Expiry.** The nearest weekly expiry on or after t with at least 2 trading days left (trading days after t, up to
   and including the expiry, counted on the index calendar; an expiry after the index file ends counts as far enough
   away). If the nearest has fewer, the next expiry, if its file is in the data and holds day t.
2. **Spot and strikes.** Spot S is the index close of the last bar from 15:00 to 15:14. The put is the strike nearest
   0.97 S and the call the strike nearest 1.03 S, among strikes of that expiry with a bar from 15:00 to 15:14 on day t;
   a strike more than 1% of S away from its target does not count (the leg is then unpriced).
3. **Implied volatility.** Each leg's price is the close of its last bar from 15:00 to 15:14. Black-76 on spot with a
   6.5% rate: forward F = S e^{rT}, prices discounted by e^{-rT}, T = calendar days from t to the expiry plus 15 minutes,
   over 365. Volatility solved by bisection on [0.0001, 5]; a price outside the model's range at those bounds leaves
   the leg unpriced.
4. **Skew** = put IV minus call IV. **z** = (skew minus its mean) / its standard deviation over the 60 trading days
   ending at t (t included), computed only with at least 40 priced days in that window; otherwise no position.
5. **Position for the next session**, entered at the close of day t's 15:15 index bar and held to the close of day
   t + 1's 15:15 bar: with direction "paper", short if z > 1, long if z < -1, flat otherwise; with direction "reverse",
   the opposite. The direction is the only grid setting; it is chosen on the fit by best Sharpe among settings that
   qualify (Newey-West t of at least 2 and more than half the calendar years up).
6. **Return** = position times (spot close of t + 1's 15:15 bar / spot close of t's 15:15 bar minus 1), the spot as a
   proxy for the near future (the data have no futures), dated to t + 1. **Costs:** round 255's Nifty futures round
   trip with 0.02% slippage a side (`r255.round_trip(0.0002)`), half of it per side: a change of position from p to q
   pays |q - p| sides (entry 1, exit 1, long to short 2); holding through consecutive days pays nothing. The cost is
   taken from the return of the interval that starts at the change.

**Timing.** The task that set this round read the option and spot closes up to and including the 15:15 bar, the same
bar whose close is traded. To keep the trade strictly after the signal, this plan reads the signal from bars up to
15:14 (closing by 15:15:00) and trades at the 15:15 bar's close (15:16:00). This is the only change to the round as
set, and it is made here, before any return is computed.

A gross fit (no costs) is saved beside the fit.

## Data check (before any fit)

On at least 90% of the fit's trading days both legs have an implied volatility.

## The bar

India idea 369, with round 266 run alongside: **0.05 / 370 = 0.000135**, with the 6-month block bootstrap and the
1.5-times-costs check, on the 30-month test.
