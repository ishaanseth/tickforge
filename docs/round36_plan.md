# Round 36 plan: shares entering the F&O ban

Written and committed before any share return was looked at around a ban. NSE's daily ban lists were downloaded to read the dates and symbols only.

## Why this round

When the open interest in a stock's futures and options passes 95% of its market-wide position limit, NSE puts the stock in the "ban period": nobody may open a new futures or options position in it until the open interest falls below 80%, so traders can only close. A ban marks a crowded trade that has to unwind, and when the crowd was short (the share fell into the ban) the unwinding means buying. Shares themselves can still be bought in the cash market during a ban, so the rule buys shares; it cannot sell them short for longer than a day, and new futures shorts are barred, so there is no short side. The idea is mine; no earlier round used the ban lists.

## The goal and the bar

Rounds 1 to 35 made 99 tests. Round 36 adds 1 idea, so **100 tests**, and a frozen rule passes only if, on the test years (2017 to 16 December 2026):

- its mean monthly return beyond Nifty is positive,
- it makes money in more than half the calendar years, and
- its one-sided Newey-West p-value (6 lags, monthly returns) is below **0.05 / 100 = 0.000500**.

## Data

- Round 8's share price panel, stock costs and fit years (2009 to 2016), round 5's Nifty futures costs, and round 35's book (open positions in equal shares of capital, against a short Nifty position of the same value, flat otherwise, with costs charged when a position opens or closes).
- New: NSE's daily ban list (`nsearchives.nseindia.com/archives/fo/sec_ban/fo_secban_DDMMYYYY.csv`) for each Nifty trading day from December 2008 to 16 December 2026, saved in `data/nseban/` with their md5s. Each file names the trade date and lists the symbols in the ban that day, or says NIL.
- **A ban entry** is a symbol on a day's list that was not on the previous trading day's list. A day with no file is skipped, and the next day's list is compared with the last list read.
- **Symbols** are matched to round 8's panel through the NSE share file of the last trading day before the ban date, as round 35 did. A share must have a close on 60 of the 80 trading days before that day, and on the entry and exit days.

## The rule

100. **Buy into the ban**: the list for trade date D is published after the close of the trading day before D, so buy the share at the close of D and sell it at the close H trading days later, against a short Nifty position of the same value. Grid: H = 5 or 10, and either every ban entry or only those whose share fell over the 5 trading days to the close before D (4 points).

## Fit, freeze and test

- **Fit:** a point qualifies with a Newey-West t of at least 2 on monthly returns beyond Nifty over 2009 to 2016 and more than half of those years up. The qualifying point with the highest Sharpe ratio is frozen with its beta.
- **Test:** 2017 to 16 December 2026, used once, only if a point is frozen.
- **Checks on a tested rule** (none can turn a fail into a pass): twice the costs, and 2017 to 2021 and 2022 on separately.

## Data check, before the fit

Ban files found per year, ban entries per year and how many were placed, and the 20 symbols with the most entries. **The check fails** if files are missing for more than 2% of trading days in either the fit or the test years, if fewer than 50 entries are placed in either, or if more than 10% of the entries in either can't be placed. Any fix is a committed amendment before the fit.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit and freeze, committed.
5. Gross run on fit years (description only).
6. One test, if anything is frozen.
7. Write-up.
