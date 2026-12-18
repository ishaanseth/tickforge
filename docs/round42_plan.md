# Round 42 plan: stock futures cheap against their share, bought, against those dear, sold

Written and committed after round 41's fit, before this side was run on its own.

**This side was chosen after seeing round 41's fit years.** Round 41 bought the dearest stock futures against their share and sold the cheapest, as Miller's (1977) argument on hard short selling suggests, and it lost 21% and 19% a year beyond the market in 2016 to 2020 (Newey-West t of −2.3 and −3.3). The opposite side would have made money in those years, so its fit results are not evidence; they only pick the basket size. The test years, January 2021 to November 2026, have not been looked at by either round, and the test there is the only evidence this round can give.

A reason the cheap side could earn: a future priced well above its share often reflects traders wanting leveraged long bets, as with the crowded long positions that India's F&O traders are known for, and those bets have tended to do badly; a future well below its share often reflects arbitrage desks that cannot borrow enough shares to close the gap.

## The bar

Rounds 1 to 41 and the fund test made 105 tests. Round 42 adds 1 idea, so **106 tests**, and a rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 106 = 0.000472**.

## The idea (106), and its grid

Round 41's score and data, with the sign reversed: buy the N cheapest stock futures against their share and sell the N dearest, on round 10's machine, costs and rules, unchanged.

- **Grid:** N = 10 or 20. 2 grid points.
- **Data check:** round 41's, which passed, is reused.
- **Fit:** expiries July 2016 to December 2020, round 10's qualification (t of at least 2, more than half the years up, at most 10% of periods skipped). Among qualifiers, the highest fit Sharpe ratio is frozen in a commit, with its beta.
- **Test:** expiries January 2021 to November 2026, run once, only if something is frozen, with round 10's checks.

## One more condition, for the way round 10 handles corporate actions

Round 10 replaces a future's day move by its share's when the two differ by more than 5%. Round 41 found that this added about 0.3% a month to the cheap side in the fit years, likely around large dividends. So the frozen rule passes only if it also has a positive mean monthly return beyond the market in the test years when each stock's period return is taken from the futures' own prices at entry and exit, with no replacement. A futures-only period return below −40% or above +67% is taken as a contract adjustment for a split or bonus, and round 10's return is used for that stock instead.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Fit, and the frozen rule if any, committed.
4. Test once, committed as run, if anything was frozen.
5. Write-up of rounds 41 and 42 together.
