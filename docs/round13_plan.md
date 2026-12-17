# Round 13 plan: the same straddles, traded less

Written and committed before any return with these settings was computed.

## Why this round

Round 12 found that delta-hedged short straddles on Indian stocks earn a large premium before costs and lose most of it to trading: on its fit years (July 2016 to December 2020 expiries), selling straddles on the 50 stocks with the most option open interest earned 13.0% a year of notional before costs and 3.1% after, and on the 10 with the highest implied volatility 24.1% before and 9.1% after. About 3 points a year went on re-setting the futures hedge at every close. Round 7 found on Nifty that hedging once a week did about as well as hedging daily.

So this round keeps everything in round 12 and trades the hedge less: once a week, or not at all. Not hedging saves all the futures trading but leaves each straddle exposed to its stock's moves; with 10 to 50 stocks a month, much of that averages out, and what is left is mostly the market's moves, which the beta adjustment and the bar judge.

This choice was made after seeing round 12's fit-year costs, so the fit years are not blind for this round, and this plan says so. No single-stock option trade has been run on 2021 to 2026, so the test years are unseen.

## The goal and the bar

Rounds 1 to 12 made 69 tests. Round 13 adds 2 ideas, so **71 tests**, and a frozen rule passes only if, on the test periods:

- its mean return is positive,
- it makes money in more than half the calendar years, and
- its one-sided Newey-West p-value (6 lags, one return per period) is below **0.05 / 71 = 0.000704**,

all judged beyond the market (the return less the frozen beta times the Nifty futures return over the same period).

## Everything else as round 12

The same data and cache, periods (entry at the close of the day after a monthly expiry, exit at the close of the day before the next), universe (the 100 stocks with the largest option open interest on the signal day), straddle (the ATM call and put, both traded), exit prices, corporate-action rule, costs (including **2% of the premium each way** on options, unchanged), fit window (July 2016 to December 2020 expiries), test window (January 2021 to November 2026, used once), qualifying rule and checks ([`docs/round12_plan.md`](round12_plan.md)).

## The hedge

- **Weekly:** futures against the straddle's Black-76 delta at the entry volatility are set at the entry close and re-set at the last trading day's close of each calendar week, then closed at the exit close (round 7's Friday rule).
- **None:** the straddle is held with no futures.

## The ideas

70. **Short straddles, traded less**: round 12's idea 67, selling straddles on the K stocks with the most option open interest. Grid: K 20, 50; hedge weekly or none (4).
71. **Dearest options, traded less**: round 12's idea 69, selling straddles on the K stocks in the universe with the highest ATM implied volatility on the signal day. Grid: K 10, 20; hedge weekly or none (4).

That is 8 grid points across 2 ideas. Round 12's daily-hedged versions are not refitted.

## Fit, freeze and test

As round 12: a grid point qualifies on the fit periods with a Newey-West t of at least 2 on its return beyond the market, more than half its years up and at most 10% of periods skipped; the qualifying point with the highest Sharpe ratio is frozen with its beta; an idea with no qualifying point is not tested. The checks on a tested rule: twice the costs, 2021 to 2023 and 2024 to 2026 separately, no market adjustment, the worst period, and the return from the option legs and from the hedge.

## Order of work

1. This plan, committed.
2. Code and unit tests, committed. Round 12's functions take the hedge setting and the idea list and bar as arguments; round 12's results must come out unchanged.
3. Fit and freeze, committed. (Round 12's data check covers this round's data.)
4. Test once, committed as run.
5. Write-up in the README, whatever the results.
