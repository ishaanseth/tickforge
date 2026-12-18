# Round 33 plan: Nifty before US Federal Reserve announcements

Written and committed before any Nifty return was looked at around a Fed date. The Fed's meeting pages were downloaded to read the dates only.

## Why this round

Lucca and Moench (2015) found that from 1994 to 2011 the S&P 500 rose about 0.5% on average in the 24 hours before scheduled Federal Open Market Committee (FOMC) announcements, which was most of the US equity premium in those years, and that several other countries' share indices rose with it. Indian markets react strongly to the Fed, and Nifty closes at 15:30 IST, hours before the 14:00 New York announcement. So Nifty's close-to-close move on the Indian day of an announcement falls inside the window where the US drift happened, and no round has used the Fed's calendar.

Round 5 tested other calendar rules on the same machine (ideas 19 to 24): weekdays, the turn of the month, expiry days, pre-holiday days, Halloween. None qualified.

## The goal and the bar

Rounds 1 to 32 made 96 tests. Round 33 adds 1 idea, so **97 tests**, and a frozen rule passes only if, on the test years (2017 to 16 December 2026):

- its mean monthly return beyond the market is positive,
- it makes money in more than half the calendar years, and
- its one-sided Newey-West p-value (6 lags, monthly returns) is below **0.05 / 97 = 0.000515**.

## Data

- Round 5's Nifty and Sensex daily files from Yahoo, unchanged, and its costs, carry, fit window (17 Sep 2007 to 31 Dec 2016), pre-sample (Sensex, Jul 1997 to Sep 2007) and test window.
- New: the Fed's meeting pages from `www.federalreserve.gov`, one historical page a year for 1997 to 2020 and the current calendar page for 2021 to 2026, saved in `data/fomc/` with their md5s.
- **Announcement dates:** the last day of each scheduled meeting. Conference calls, notation votes, and meetings marked unscheduled or cancelled are left out, as Lucca and Moench did.

## The rule

96 was round 32; this is idea **97. Before the Fed** (Lucca and Moench 2015):

- For each announcement date A, the Indian trading day j is the last day on or before A in round 5's calendar, if it is at most 3 calendar days before A (otherwise the event is dropped).
- Hold the Nifty future long from the close h trading days before j to the close of j; flat otherwise. Grid: h = 1, 2 (2 points).
- Round 5's costs (round trip per event) and carry.

## Fit, freeze and test

- **Fit:** round 5's rule. A point qualifies with a Newey-West t of at least 2 on monthly returns beyond the market over the fit years, more than half of those years up, and a positive mean on the Sensex pre-sample. The qualifying point with the highest Sharpe ratio is frozen with its beta.
- **Test:** 2017 to 16 December 2026, used once, only if a point is frozen.
- **Checks on a tested rule** (none can turn a fail into a pass): twice the costs, carry of 3% and 7%, and 2017 to 2021 and 2022 on separately.

## Data check, before the fit

The count of scheduled announcements per calendar year and how many map to an Indian trading day. **The check fails** if any year from 1998 to 2025 has fewer than 7 or more than 9 scheduled announcements (the Fed holds 8 a year), or if more than 5% of announcements in the fit or test windows map to no Indian day. Any fix is a committed amendment before the fit.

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
