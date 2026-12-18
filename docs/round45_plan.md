# Round 45 plan: shares added to the Nifty Next 50

Written and committed before any share return was looked at around a Nifty Next 50 change. Only the notices' dates, headings and names were read, to count the additions (about 10 a year).

## Why this round

Round 35 bought shares added to the Nifty 50 and found too few of them to test well. The Nifty Next 50 (called the CNX Nifty Junior until 2015) changes about three times as often, and funds that track it, and the Nifty 100 and Nifty 200 baskets that contain it, have to buy its new members at the close before the change. A trader who buys after the announcement may again be paid for supplying the shares (Shleifer 1986). Index funds on the Next 50 were small before about 2018, so the fit years may show little; that is a reason the round may fail, and it is stated here before any number is seen.

Round 35 (Nifty 50 additions) and round 37 (Nifty 50 deletions) are the related earlier tests. This round is counted as a new idea.

## The goal and the bar

Rounds 1 to 44 made 108 tests. Round 45 adds 1 idea, so **109 tests**, and a frozen rule passes only if, on the test years (2017 to 16 December 2026):

- its mean monthly return beyond Nifty is positive,
- it makes money in more than half the calendar years, and
- its one-sided Newey-West p-value (6 lags, monthly returns) is below **0.05 / 109 = 0.000459**.

## Data

- Round 35's 666 NSE Indices notices (`data/niftyidx/`, with their md5s) and its reader, round 8's share price panel and stock costs, and round 5's Nifty futures costs. Fit years 2009 to 2016 and test years 2017 on, as in rounds 8 and 35.
- **Additions.** A notice's section for the index is the one headed "Nifty Next 50", "Nifty Next 50 Index", "CNX Nifty Junior" or "CNX Nifty Junior Index" (with or without a trailing colon or "S&P"). Its additions are the rows of the table after "being included", "will be included" or "following inclusion", read as round 35 reads them, with round 35's dates (the press release list's date for the announcement, the notice's "effective from" date for the change) and its rule that a share announced again before it joins is one addition.
- **Shares leaving the Nifty 50 are left out.** A share that the same notice drops from the Nifty 50 usually joins the Next 50 at the same time. Nifty 50 funds, which are far larger, sell it, so it is not a forced buy. It is dropped and counted.
- Symbols, the match to round 8's panel, and the need for closes on 60 of the 80 trading days before the announcement and on the entry and exit days, as in round 35.

## The rule

109. **Buy the Next 50 additions**: buy each added share at the close of the first trading day after its announcement and sell it at the close of exit day X, against a short Nifty position of the same value. Grid: X = the last trading day before the effective date, or the trading day before that (2 points). The book holds the open additions in equal shares of capital each day, flat otherwise. Costs on each entry and exit: round 8's stock costs and round 5's Nifty futures costs, as in round 35.

## Fit, freeze and test

- **Fit:** a point qualifies with a Newey-West t of at least 2 on monthly returns beyond Nifty over 2009 to 2016 and more than half of those years up. The qualifying point with the highest Sharpe ratio is frozen with its beta.
- **Test:** 2017 to 16 December 2026, used once, only if a point is frozen.
- **Checks on a tested rule** (none can turn a fail into a pass): twice the costs, and 2017 to 2021 and 2022 on separately.

## Data check, before the fit

The additions per year, how many were placed, how many were left out as Nifty 50 leavers, and every addition with its dates and symbol. **The check fails** if fewer than 20 additions are placed in either the fit or the test years, or if more than 10% of the additions in either (Nifty 50 leavers aside) can't be placed. Any fix is a committed amendment before the fit.
