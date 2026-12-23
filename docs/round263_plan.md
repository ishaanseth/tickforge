# Round 263 plan: "hero-zero" option buying on Nifty expiry afternoons

Written and committed before any return was computed. Same data and split as round 262
([`round262_plan.md`](round262_plan.md)): Hugging Face 1-minute Nifty index and weekly option bars, fit June 2021 to
December 2023, one test January 2024 to June 2026.

## Where the idea comes from

Buying cheap out-of-the-money Nifty options in the last hours of expiry day, hoping for a 3x to 10x move ("hero or
zero"), is among the most promoted trades on Indian trading YouTube and Instagram. Round 262 tested the opposite side
(selling at 9:20) and found its gain on the test years; buying is the mirror and is expected to lose to time decay, but
it is tested as taught, and counted.

## The rules (expiry days only, nearest weekly expiry)

Spot readings use the index bar's close; option fills use the close of the last option bar from 13:56 to 14:00 for
entry and the close of the last bar from 15:00 to 15:15 for exit.

366. **Strangle buy:** at 14:00 buy 1 lot of the call at the first strike (multiple of 50) at least 0.5% above spot and
     1 lot of the put at the first strike at least 0.5% below spot.
367. **Trend buy:** at 14:00 buy 1 lot of the option on the side of the day's move (call if spot at 14:00 is above spot
     at 9:20, put otherwise) at the first strike beyond spot (out of the money).

**Exit:** each leg is sold at the first later bar whose high reaches the target (entry times the target multiple), at
the target or the bar's open if higher; otherwise at the 15:00 to 15:15 close. **Grid:** target in {3x, none}; the
setting with the best fit Sharpe among those that qualify is frozen.

A day's return is the profit in index points after round 262's costs (STT on the sale, stamp on the purchase, fees,
Rs 20 an order over a 75 lot, slippage the larger of 1% and 0.5 point) divided by spot at 14:00.

## Data check (before any fit)

Every leg priced at entry and exit on at least 90% of the fit's expiry days (far strikes are sparser than at the money,
so the bar is 90% rather than 95%).

## The bar

India ideas 366 and 367: **0.05 / 367 = 0.000136**, with the 6-month block bootstrap and the 1.5-times-costs check.
Qualify with a Newey-West t of at least 2 and more than half the calendar years up.
