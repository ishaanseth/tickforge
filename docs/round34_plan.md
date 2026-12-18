# Round 34 plan: Bank Nifty before RBI policy announcements

Written and committed before any Bank Nifty return was looked at around an RBI date. The RBI's policy pages were downloaded to read the dates only.

## Why this round

Round 33 tested the US pre-announcement drift (Lucca and Moench 2015) on Nifty: positive on 2007 to 2016 but far from the bar. The same paper's argument, that investors are paid for holding risk into a scheduled central-bank decision, applies to India's own central bank, and Bank Nifty is the index most tied to Indian interest rates. The RBI announces during Indian trading hours (between 10:00 and 14:30 IST over these years), so the window before an announcement ends at the previous day's close.

## The goal and the bar

Rounds 1 to 33 made 97 tests. Round 34 adds 1 idea, so **98 tests**, and a frozen rule passes only if, on the test years (2017 to 16 December 2026):

- its mean monthly return beyond Bank Nifty itself is positive,
- it makes money in more than half the calendar years, and
- its one-sided Newey-West p-value (6 lags, monthly returns) is below **0.05 / 98 = 0.000510**.

## Data

- Round 5's Bank Nifty daily file from Yahoo, unchanged, and round 5's costs (Bank Nifty slippage), carry, fit window (17 Sep 2007 to 31 Dec 2016) and test window. No pre-sample: Bank Nifty on Yahoo starts in September 2007, and the RBI's pages for the 1990s are grouped in one archive.
- New: the RBI's monetary policy listing (`www.rbi.org.in/Scripts/Annualpolicy.aspx`), one page per financial year from 2007-08 to 2026-27, saved in `data/rbi/` with their md5s.
- **Announcement dates.** Each page lists dated entries, each with a title. An entry counts when its title contains "Policy" and none of "Minutes", "Schedule", "Macro", "Report" or "Committee" (those are minutes, calendars, the background papers released the day before, and reports). Counted dates less than 8 days apart are one announcement, dated by the earliest (transcripts and speeches follow a day or more later). Off-cycle decisions listed with such a title count; announcements made only in a speech or press release with another title do not.

## The rule

98. **Before the RBI**: for each announcement date A, hold the Bank Nifty future long over the h Indian trading days ending at the last close strictly before A; flat otherwise. Grid: h = 1, 2 (2 points).

## Fit, freeze and test

- **Fit:** a point qualifies with a Newey-West t of at least 2 on monthly returns beyond Bank Nifty over the fit years and more than half of those years up. The qualifying point with the highest Sharpe ratio is frozen with its beta.
- **Test:** 2017 to 16 December 2026, used once, only if a point is frozen.
- **Checks on a tested rule** (none can turn a fail into a pass): twice the costs, carry of 3% and 7%, and 2017 to 2021 and 2022 on separately.

## Data check, before the fit

The announcements per financial year, and how many have an Indian trading day before them inside the data. **The check fails** if any financial year from 2007-08 to 2025-26 has fewer than 4 or more than 10 announcements (8 a year before 2014, 6 since the committee began in 2016), or if more than 5% of announcements in the fit or test windows cannot be placed. The check lists every date, so they can be read against the RBI's own record. Any fix is a committed amendment before the fit.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit and freeze, committed.
5. Gross run on fit years (description only).
6. One test, if anything is frozen.
7. Write-up.

## Reference

Lucca, D. O. and Moench, E. (2015). The pre-FOMC announcement drift. *Journal of Finance* 70(1), 329-371.
