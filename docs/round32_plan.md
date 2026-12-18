# Round 32 plan: the slope of option volatility across expiries

Written and committed before any far-expiry option was read for this round. Round 12 read each signal day's options of the period expiry only, so no option of the expiry after it has been used for a signal, and nothing below has been computed.

## Why this round

Vasquez (2017) found that US delta-hedged straddles earn more when the stock's implied volatility for a later expiry is above that for the nearest expiry (an upward slope), and less when the curve is inverted. An inverted curve usually means the near month holds something the market fears, such as results, and that fear tends to be overpriced.

Round 12 found that on Indian stock options, books that buy straddles lose most of the premium to costs (its long-short volatility gap, idea 68, lost 11% to 14% a year with t below −3), while selling the dearest options (idea 69) earned 5% to 7% a year on fit years with t of about 1.1. So this round only sells: it sells hedged straddles where the curve is most inverted, the side where Vasquez's straddles earned least, and does not pay to buy the other side. That choice is made now, from round 12's fit years, before the slope is computed.

## The goal and the bar

Rounds 1 to 31 made 95 tests. Round 32 adds 1 idea, so **96 tests**, and a frozen rule passes only if, on the test periods:

- its mean return beyond the market is positive,
- it makes money in more than half the calendar years, and
- its one-sided Newey-West p-value (6 lags, one return per period) is below **0.05 / 96 = 0.000521**.

## Data

- Round 12's data, periods, universe, straddles, delta hedge, costs, fit and test windows, unchanged (`docs/round12_plan.md`).
- New: from the NSE F&O file of each signal day (already downloaded for round 9), the stock options and futures of the **next expiry after the period expiry** (about two months out), read with round 12's reader.

## The score

On the signal day, for each stock in round 12's universe (the 100 with the largest option open interest):

- **Near volatility:** round 12's at-the-money implied volatility for the period expiry (the mean of the call's and the put's at the strike nearest that future, both traded).
- **Far volatility:** the same for the next expiry: its future's close (or settlement price) as the forward, calendar days to that expiry over 365, the call and put at the strike nearest that future, both traded on the signal day, Black-76 as in round 10.
- **Slope:** far volatility less near volatility. A stock without both is not ranked.

## The idea

96. **Inverted volatility curve** (after Vasquez 2017): sell delta-hedged at-the-money straddles of the period expiry on the K stocks with the lowest slope, held as in round 12 (entry at the close after the signal day, exit at the close before expiry, hedged daily). Grid: K = 10, 20 (2 points). A period with fewer than 4K ranked stocks, or fewer than K / 2 straddles held, is held in cash and counted as skipped.

## Fit, freeze and test

- **Fit:** expiries from July 2016 to December 2020. A grid point qualifies if its return beyond the market has a Newey-West t of at least 2, more than half its fit calendar years are up and at most 10% of its fit periods are skipped. The qualifying point with the highest Sharpe ratio is frozen with its beta. If none qualifies, nothing is tested.
- **Test:** expiries from January 2021 to November 2026, used once.
- **Checks on a tested rule** (none can turn a fail into a pass): twice the costs; 2021 to 2023 and 2024 to 2026 separately; no market adjustment; the worst period; the share of the return from the option legs and from the hedge.

## Data check, before the fit

Over the fit periods: the number of universe stocks with a slope, and with a slope and a straddle at entry. **The check fails** if fewer than 40 stocks (4K at K = 10) have both in more than 10% of fit periods. Any fix is a committed amendment before the fit. The check also reports the median slope, so a sign error shows (the curve is usually flat to slightly upward).

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit and freeze, committed.
5. Gross run on fit years (description only).
6. One test, if anything is frozen.
7. Write-up.

## Reference

Vasquez, A. (2017). Equity volatility term structures and the cross-section of option returns. *Journal of Financial and Quantitative Analysis* 52(6), 2727-2754.
