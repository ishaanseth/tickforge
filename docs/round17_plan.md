# Round 17 plan: the same calendar month, a year or more ago

Written and committed before any of these rules was run. Heston and Sadka (2008) found that a US stock's return in a calendar month tends to repeat in the same calendar month of later years, up to twenty years on, while its returns in the other months tend to reverse. Keloharju, Linnainmaa and Nyberg (2016) found the same across countries and asset classes. Nothing in rounds 1 to 16 used a stock's own calendar month, so the fit years (2009 to 2016) and the test years (2017 on) are unseen for these scores, although round 8's machine has been run on both for other scores.

## Machine

Round 8's, unchanged: at each month end, the 200 most traded NSE company shares with 230 of the last 250 days priced; buy the N with the highest score in equal weights, held against a short in Nifty of the same value; round 8's costs; fit on 2009 to 2016, frozen on the best qualifying Sharpe, tested once from January 2017. A score uses only month ends up to the signal month end.

A stock's month is valid when it has a close on at least 80% of that month's trading days. Its monthly return is the change in round 8's split-adjusted price index over the month. If fewer than 2N eligible stocks have a score at a month end, the book does not trade that month (it keeps its holdings, or has not started).

## Ideas (79 and 80), 6 grid points

- **79. Same month (Heston and Sadka).** The average of the stock's returns in the coming calendar month over the last Y years: Y = 1 (only the same month last year, Jegadeesh 1990), or Y = 5 with at least 3 valid years. N = 20 or 40.
- **80. Same month less the other months (mine).** Over the last 5 years, the average same-month return less the average of the other 55 months, needing 3 valid same months and 80% of the other months. It buys stocks whose coming month has been unusually good for them, after taking out what they earn in a usual month. N = 20 or 40.

## The bar

Rounds 1 to 16 and the fund test made 78 tests. Round 17 adds 2, so **80 tests**, and a frozen rule passes only if, from 2017 on, its mean monthly return beyond the market is positive, more than half its years are up, and its one-sided Newey-West p (6 lags) is below **0.05 / 80 = 0.000625**. A setting qualifies on the fit with a Newey-West t of at least 2 and more than half its years up.

## Data check (before the fit)

Month ends must be consecutive calendar months. Each idea's setting with N = 40 needs at least 80 scored eligible stocks in at least 90% of month ends from December 2010 to November 2016 (the first that can have 3 years of history). If not, it is reported and the idea is dropped before the fit, still counted.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit and freeze, committed.
5. Test once, committed as run.
6. Write-up.

## Amendment 1 (after the data check, before any fit)

The data check failed for idea 80 only: with N = 40 it had 80 or more scored stocks in 87.5% of the checked month ends, short of 90%. The cause is the plan's own window. Idea 80 needs 44 of the last 55 other months, and the share files start in October 2007, so it cannot score most stocks before late 2011; the check began in December 2010, which suits idea 79's three years. As the plan says, idea 80 is dropped before the fit and still counted, so the bar stays at 0.05 / 80. Idea 79 passed (100% of month ends with at least 80 scored stocks for both settings) and goes on to the fit unchanged.

## Note added with the write-up

The plan's first paragraph says nothing in rounds 1 to 16 used a stock's own calendar month. That holds for single shares, but round 6 (idea 37) tried same-month seasonality on Indian sector indices, and nothing qualified. This note changes no rule.
