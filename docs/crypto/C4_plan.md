# Crypto round C4 plan: Bitcoin held into scheduled Fed announcements

Written and committed before running anything. Same method as C1 to C3 ([`METHOD.md`](METHOD.md)): Yahoo daily
Bitcoin closes (UTC days), long or cash, 0.3% a side, fit 2015 to 2020, one test January 2021 to November 2026.

## The idea (crypto idea 13)

Stocks have tended to rise in the day before scheduled Fed announcements (Lucca and Moench, 2015), and crypto
traders watch Fed days closely. Hold Bitcoin over the UTC day before each scheduled FOMC announcement and over the
announcement's own UTC day (the statement comes at 14:00 in Washington, 18:00 or 19:00 UTC, inside that day), cash
otherwise. Announcement dates are the scheduled meetings' second days from the Fed's own meeting pages (round 33's
parser, `make data-fomc`); they are published a year ahead, so the holding is known in advance. Unscheduled meetings
are left out.

## The bar

13 crypto ideas so far, so the bar is **0.05 / 13 = 0.0038**, with the 6-month block bootstrap and the
1.5-times-costs check. Qualify on the fit with a Newey-West t of at least 2 and more than half the calendar years up.
Only about 16 days a year are held, so the rule needs a large effect to qualify.
