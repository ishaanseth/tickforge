# Round 18 plan: an unusual burst of trading

Written and committed before any of these rules was run. Gervais, Kaniel and Mingelgrin (2001) found that US stocks traded unusually heavily over a day or a week go on to beat the market over the next month, and read it as attention: heavy trading puts a stock in front of new buyers. No round so far ranked shares by a change in their own trading, so the fit years (2009 to 2016) and the test years (2017 on) are unseen for these scores, although round 8's machine has been run on both for other scores.

## Machine

Round 8's, unchanged, as round 17 used it: at each month end, the 200 most traded NSE company shares; buy the N with the highest score in equal weights against a short in Nifty of the same value; round 8's costs; fit on 2009 to 2016, frozen on the best qualifying Sharpe; tested once from January 2017. A month end where fewer than 2N eligible shares have a score is not traded.

## Ideas (81 and 82), 6 grid points

- **81. Volume shock (Gervais, Kaniel and Mingelgrin).** The share's average rupees traded over the last W days divided by its average over the 120 days before them, less 1; buy the highest. W = 5 or 20, N = 20 or 40. Both windows need a close on at least 80% of their days.
- **82. Shares nobody is trading (mine).** The same ratio with W = 20, buying the lowest: shares whose trading has dried up. If attention lifts prices, its absence might leave them cheap. N = 20 or 40.

## The bar

Rounds 1 to 17 and the fund test made 80 tests. Round 18 adds 2, so **82 tests**, and a frozen rule passes only if, from 2017 on, its mean monthly return beyond the market is positive, more than half its years are up, and its one-sided Newey-West p (6 lags) is below **0.05 / 82 = 0.000610**. A setting qualifies on the fit with a Newey-West t of at least 2 and more than half its years up.

## Data check (before the fit)

Each idea, at N = 40 and its longest window, needs at least 80 scored eligible shares in at least 90% of month ends in 2009 to 2016. An idea that fails is dropped before the fit and still counted.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit and freeze, committed.
5. Test once, committed as run.
6. Write-up.
