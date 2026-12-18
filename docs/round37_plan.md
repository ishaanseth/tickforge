# Round 37 plan: shares dropped from the Nifty 50

Written and committed before any share return was looked at around a deletion. Round 35's notices from NSE Indices are reused; no new data is downloaded.

## Why this round

When a share is dropped from the Nifty 50, every fund that tracks the index has to sell it at the close before the change takes effect, whatever the price. In the US, shares dropped from the S&P 500 fall into that close and then recover most of the fall over the following weeks, while added shares keep most of their gain (Chen, Noronha and Singal 2004). Round 35 tested the buying side in India and found nothing. This round tests the other side: buy what the funds were forced to sell, at the close where they sell it, and hold it while the price recovers. Shares dropped from the Nifty 50 are large and liquid, so costs are low. With about 3 deletions a year, the test has little power.

## The goal and the bar

Rounds 1 to 36 made 100 tests. Round 37 adds 1 idea, so **101 tests**, and a frozen rule passes only if, on the test years (2017 to 16 December 2026):

- its mean monthly return beyond Nifty is positive,
- it makes money in more than half the calendar years, and
- its one-sided Newey-West p-value (6 lags, monthly returns) is below **0.05 / 101 = 0.000495**.

## Data

- Round 8's share price panel, stock costs and fit years (2009 to 2016), round 5's Nifty futures costs, and round 35's book (open positions in equal shares of capital, against a short Nifty position of the same value, flat otherwise, with costs charged when a position opens or closes).
- Round 35's 666 notices from NSE Indices, read as round 35 read them (the Nifty 50's section under its old and new names, the effective date, the table header split over lines, and round 35's name-to-symbol matching and its two names entered by hand). **Deletions** are the rows of the table after "being excluded", "will be excluded" or "following exclusion". The same share announced again before it leaves is one deletion: the first announcement date and the latest notice's effective date.
- **Symbols** are matched to round 8's panel through the NSE share file of the last trading day on or before the announcement, as in round 35. A share must have a close on 60 of the 80 trading days before the announcement.
- **A share that stops trading** before the exit day, because it merged into another company or was delisted, cannot be held for the whole period. It is dropped and counted under its own reason, "stopped trading", and those drops do not count toward the 10% limit in the data check, because the rule can't trade them, not because the data is missing.

## The rule

101. **Buy the deletions**: buy each dropped share at the close of the last trading day before its effective date (the close where index funds sell it), and sell it at the close H trading days later, against a short Nifty position of the same value. Grid: H = 10 or 20 trading days (2 points). The book holds open deletions in equal shares of capital each day, flat otherwise.

## Fit, freeze and test

- **Fit:** a point qualifies with a Newey-West t of at least 2 on monthly returns beyond Nifty over 2009 to 2016 and more than half of those years up. The qualifying point with the highest Sharpe ratio is frozen with its beta.
- **Test:** 2017 to 16 December 2026, used once, only if a point is frozen.
- **Checks on a tested rule** (none can turn a fail into a pass): twice the costs, and 2017 to 2021 and 2022 on separately.

## Data check, before the fit

The deletions per year, how many were placed in the panel, and every deletion with its dates, symbol and reason if dropped, so they can be read against NSE Indices' own record. **The check fails** if fewer than 10 deletions are placed in either the fit or the test years, or if more than 10% of the deletions in either can't be placed for any reason other than "stopped trading". Any fix is a committed amendment before the fit.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit and freeze, committed.
5. Gross run on fit years (description only).
6. One test, if anything is frozen.
7. Write-up.

## Reference

Chen, H., Noronha, G. and Singal, V. (2004). The price response to S&P 500 index additions and deletions: evidence of asymmetry and a new explanation. *Journal of Finance* 59(4), 1901-1930.
