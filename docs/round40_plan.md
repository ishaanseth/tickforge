# Round 40 plan: after a split or bonus issue

Written and committed before any share return was looked at after a split or bonus. Round 8's split events, which it took from Yahoo Finance to adjust prices, were counted by year only.

## Why this round

Ikenberry, Rankine and Stice (1996) found that US shares kept beating the market for a year after a stock split, as if investors were slow to take in the good news a split signals: managers split shares they expect to keep rising. Indian companies split shares and issue bonus shares often, and both are popular with retail investors. No earlier round used splits or bonuses as a signal; round 8 only used them to adjust prices. The rule holds for months, so costs are small.

## The goal and the bar

Rounds 1 to 39 made 103 tests. Round 40 adds 1 idea, so **104 tests**, and a frozen rule passes only if, on the test years (2017 to 16 December 2026):

- its mean monthly return beyond the market is positive,
- it makes money in more than half the calendar years, and
- its one-sided Newey-West p-value (6 lags, monthly returns) is below **0.05 / 104 = 0.000481**.

## Data

- Round 8's share panel, its stock costs, its universe (the 200 most traded company shares at each month end) and fit years (2009 to 2016); round 5's Nifty futures costs; round 35's book (open positions in equal shares of capital, against a short Nifty position of the same value, flat otherwise, with costs charged when a position opens or closes).
- **Events:** round 8's split and bonus events from Yahoo Finance (`data/nsecm/splits/`, already saved with their md5s), each with its ratio. The ex-date is found as round 8 found it: the trading day within 3 of Yahoo's date where the close over the last close before it, times the ratio, is within 25% of 1. An event with no such day is dropped and counted.
- **Universe:** an event counts only if the share was among round 8's 200 most traded at the last month end before its ex-date.
- **Survivorship.** Round 8 fetched Yahoo's events for every share ever in its universe, but Yahoo has no record of some shares that have since been delisted or renamed, so their splits are missing, and a rule that only sees survivors' splits could look better than it is. Round 8 left a daily move beyond 40% in place only where no split explained it. Those left-over moves on shares in the universe are the upper bound on missed splits, and the data check counts them.

## The rule

104. **Buy after a split or bonus**: buy the share at the close of its ex-date and sell it at the close H trading days later, against a short Nifty position of the same value. Grid: H = 60 or 120 trading days (about 3 or 6 months), 2 points. A share with no close on the exit day is held to its last close, as round 8's book does, and charged round 8's delisting loss of 30% if it stops trading for more than 5 days.

## Fit, freeze and test

- **Fit:** a point qualifies with a Newey-West t of at least 2 on monthly returns beyond the market over 2009 to 2016 and more than half of those years up. The qualifying point with the highest Sharpe ratio is frozen with its beta.
- **Test:** 2017 to 16 December 2026, used once, only if a point is frozen.
- **Checks on a tested rule** (none can turn a fail into a pass): twice the costs, and 2017 to 2021 and 2022 on separately.

## Data check, before the fit

Events per year, how many were placed, and the left-over moves beyond 40% on shares in the universe. **The check fails** if fewer than 30 events are placed in either the fit or the test years, if more than 10% of the events in the universe can't be placed, or if the left-over moves beyond 40% on shares in the universe are more than 10% of the placed events in either window. Any fix is a committed amendment before the fit.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit and freeze, committed.
5. Fit years before costs (description only).
6. One test, if anything is frozen.
7. Write-up.

## Reference

Ikenberry, D. L., Rankine, G. and Stice, E. K. (1996). What do stock splits really signal? *Journal of Financial and Quantitative Analysis* 31(3), 357-375.
