# Round 264 plan: trading the Nifty for the day on the morning put-call ratio

Written and committed before any return was computed. Same data and split as rounds 262 and 263: Hugging Face
1-minute Nifty index and weekly option bars, fit June 2021 to December 2023, one test January 2024 to June 2026.

## Where the idea comes from

The put-call ratio of open interest (PCR) is quoted all over Indian trading social media as a morning read on the day:
"PCR above 1.3, bulls in control; below 0.7, bears". Others read it the other way, as a crowded side to fade.

## The rule (India idea 368)

Each trading day, from the nearest weekly expiry's option bars:

1. **PCR at 9:20:** for every strike, take each call's and each put's open interest from its last bar from 9:15 to 9:20
   that day; PCR = total put open interest / total call open interest.
2. **Position from 9:20 to 15:15:** if PCR is above 1.3, one direction; below 0.7, the other; otherwise flat. The
   direction (follow: long above 1.3, short below 0.7; or fade: the reverse) is the one setting chosen on the fit
   years, by best Sharpe among settings that qualify.
3. **Return:** the spot index's move from the close of the 9:20 bar to the close of the 15:15 bar (the data have no
   futures; intraday, the near future moves with the spot), less round 255's Nifty futures round trip (0.071%: STT,
   stamp, fees and 0.02% slippage a side), on each day with a position.

## Data check (before any fit)

On at least 95% of the fit's trading days, at least 20 strikes have a 9:15 to 9:20 bar with open interest on each side.

## The bar

India idea 368: **0.05 / 368 = 0.000136**, with the 6-month block bootstrap and the 1.5-times-costs check. Qualify with
a Newey-West t of at least 2 and more than half the calendar years up.
