# Round 11 plan: does the build-up rule work backwards?

Written and committed before any of this round's signals or returns were computed.

## Why this round

Round 10 tested the Indian trading-desk rule called "long build-up": among stocks whose futures open interest rose over the last 5 trading days, buy the ones whose price rose most and sell the ones whose price fell most. On its fit years (July 2016 to December 2020 expiries) it lost 22.5% a year at N = 10 and was down in all 5 years. Its Newey-West t was −2.17. A rule that loses that reliably, before costs of about 3% a year, may be a rule that works backwards: the stocks that traders pile into on a rise fall back over the next month, and those they pile into on a fall recover. That is the short-term reversal found in US stocks (Lehmann 1990; Jegadeesh 1990).

Round 10 ran no rule from this family on 2021 to 2026, so those years are unseen for every idea below. The fit years are not: the reversed rule's fit result is known from round 10, and the other three ideas share its 5-day price signal. This round says so rather than pretending its fit is blind, and it does not tune the reversed rule at all.

Round 8 tested last month's losers on shares (idea 51), held for a month with delivery charges, and it did not pass. This round uses stock futures, whose charges are about a fifth of delivery's, and a 5-day signal instead of a month's.

## The goal and the bar

Rounds 1 to 10 made 62 tests. Round 11 adds 4 ideas, so **66 tests**, and a frozen rule passes only if, on the test periods:

- its mean return is positive,
- it makes money in more than half the calendar years, and
- its one-sided Newey-West p-value (6 lags, one return per period) is below **0.05 / 66 = 0.000758**,

all judged beyond the market (the return less the frozen beta times the Nifty futures return over the same period).

## Data, periods, book and costs

Exactly round 10's ([`docs/round10_plan.md`](round10_plan.md), with its amendment 1): the same cache of stock futures from NSE's daily F&O files, the same monthly periods (signal on each monthly expiry day, enter at the next day's close in the contract expiring at the next expiry, hold to that expiry), the same corporate-action rule, the same long-short book per rupee of the long side, the same costs (round 5's futures charges and 0.05% slippage each way, a buy and a sale per position per period), the same rule for thin periods (fewer than 4N stocks with a signal: held in cash and counted as skipped) and the same fit and test windows: **fit** on expiries from July 2016 to December 2020 (54 periods), **test** once on January 2021 to November 2026 (71 periods).

The 5-day move of a stock is the change in its period contract's price (close, or settlement price when it did not trade) from 5 trading days before the signal day to the signal day. Open interest is the stock's total futures open interest across all expiries on those two days.

## The ideas

63. **The build-up rule reversed** (round 10's idea 60 at W = 5, N = 10, turned around): among stocks whose open interest rose over the 5 days, buy the 10 whose price fell most and sell the 10 whose price rose most. **No grid and no tuning**: it is frozen as written. The fit window is used only to estimate its beta and to report its fit-years numbers, which are round 10's turned around; it does not have to qualify.
64. **Five-day reversal in stock futures** (Lehmann 1990; Jegadeesh 1990): every stock with a period-contract price, whatever its open interest did; buy the N with the lowest 5-day move, sell the N with the highest. Grid: N 10, 20 (2).
65. **Reversal where open interest fell** (mine): as 64, but only among stocks whose open interest fell over the 5 days, to see whether closing positions rather than new ones carry the reversal. Grid: N 10, 20 (2).
66. **Expiry-day reversal** (a random idea; Vipul 2005 found price effects around NSE's expiries): the period contract's 1-day move on the expiry day itself; buy the N with the lowest, sell the N with the highest. Grid: N 10, 20 (2).

That is 7 grid points across 4 ideas.

## Fit, freeze and test

- **Fit (ideas 64 to 66):** a grid point qualifies if its return beyond the market has a Newey-West t of at least 2, more than half its fit calendar years are up and at most 10% of its fit periods are skipped. The qualifying point with the highest Sharpe ratio is frozen with its beta. An idea with no qualifying point is not tested.
- **Idea 63** is frozen as written, with its fit-window beta, and always tested.
- **Test:** January 2021 to November 2026, once.
- **Checks on each tested rule** (none can turn a fail into a pass): twice the costs; 2021 to 2023 and 2024 to 2026 separately; the raw long-short return with no market adjustment; the long and short sides separately against the market; the worst period.

## Order of work

1. This plan, committed.
2. Code and unit tests, committed. Round 10's fit and test functions take the idea list and the bar as arguments so round 11 can reuse them; round 10's results must come out unchanged.
3. Data check: signal coverage per idea at N = 10. The check fails if any idea's signal covers fewer than 40 stocks in more than 10% of fit periods. Any fix is a committed amendment before the fit.
4. Fit and freeze, committed.
5. Test once, committed as run.
6. Write-up in the README, whatever the results.

## Amendment 1, before the fit: idea 65 is withdrawn

The data check failed for one idea only. Among stocks whose open interest fell over the 5 days before an expiry, fewer than 40 had a signal in 13.0% of the fit periods (median 75, lowest 17), above the 10% limit. The other three ideas pass (63: 3.7% of periods below 40; 64 and 66: none). No return of any idea had been computed.

Idea 65 is withdrawn rather than re-gridded to a smaller N, because a book of 5 stocks a side would be a different and noisier rule. The bar stays at **66 tests** (p below 0.000758), which is stricter than counting 65. Nothing else changes.
