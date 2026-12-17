# Round 21 plan: the moon and Nifty futures

Written and committed before any moon-phase rule was run on any Indian price. A "random" idea of the kind the brief asked for, with a literature behind it: in 48 countries, stock returns were lower in the 15 days around a full moon than in the 15 days around a new moon, by 3% to 5% a year (Yuan, Zheng and Zhu 2006), and US returns were higher around new moons (Dichev and Janes 2003). No earlier round used the moon.

## The bar

Rounds 1 to 20 and the fund test made 84 tests. Round 21 adds 1 idea, so **85 tests**, and a rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 85 = 0.000588**.

## The idea (85), and its grid

Round 5's machine, unchanged: Nifty 50 index futures, close to close, round 5's costs at 2026 rates and its carry of 5% a year, monthly returns beyond the market with the beta frozen on the fit years.

- **The moon's age** on each trading day is the time since the last new moon at India's close (15:30 IST, 10:00 UTC), from the mean synodic month of 29.530588853 days counted from Meeus's mean new moon of 6 Jan 2000 (Julian day 2451550.09766). The mean moon can be up to about 15 hours from the true one, which is under a trading day. (Amendment 1, before any code: the first version counted from the true new moon of 6 Jan 2000 at 18:14 UTC, which would have added about 4 hours of error to every date.) A day is **near the new moon** if its age is within k days of a new moon, and **near the full moon** if within k days of half a cycle.
- **Grid:** k = 3 or 7 days, and two modes: **long-flat**, long Nifty futures on days near the new moon and flat otherwise; **long-short**, also short on days near the full moon. 4 grid points.
- The moon is known in advance, so a day's position uses nothing from that day's prices.

## Fit, pre-sample check and test

As in round 5:

- **Fit:** 17 Sep 2007 to 31 Dec 2016. A grid point qualifies with a Newey-West t of at least 2, money made in more than half the fit years, and a positive return beyond the Sensex on the pre-sample years, 1 Jul 1997 to 14 Sep 2007, run on the Sensex alone. Among qualifiers, the highest fit Sharpe ratio is frozen in a commit.
- **Test:** 1 Jan 2017 to 16 Dec 2026, run once, only if a rule is frozen. Nifty's 2017 to 2026 prices were seen in rounds 5 and 6 for other rules, but never for any moon rule.
- Reported with the test: twice the costs, a carry of 3% and 7%, and 2017 to 2021 and 2022 on separately.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Fit, and the frozen rule if any, committed.
4. Test once, committed as run, if anything was frozen.
5. Write-up.
