# Round 79 plan: timing the Nifty from who holds index futures

Written and committed before these rules were run on any years, and before the data was downloaded, under
[`METHOD.md`](METHOD.md).

## Where the ideas come from (METHOD rule 3)

Every evening NSE publishes how many index futures each kind of participant holds long and short: clients (mostly
retail), domestic institutions, foreign institutions (FIIs) and proprietary desks. Indian market commentary reads
FIIs' index futures positioning as "smart money" and clients' as a contrary sign. No round of this project has used
these files, so the three ideas below are new (156 to 158), with a real fit.

- **156. FII long share level:** FIIs' index futures longs over their longs plus shorts. Long the Nifty future when
  the share is above its trailing median, short when below.
- **157. FII long share change:** long when the FII long share rose over the last k trading days, short when it fell.
- **158. Clients against the crowd:** clients' long share above its trailing median: short; below: long.

Shares are ratios of contracts held by one participant, so changes in lot sizes do not move them.

## The bar (METHOD rule 4)

155 tests so far; round 79 adds 3 ideas, so **158 tests**, and the bar is **0.05 / 158 = 0.000316**, with the
bootstrap and 1.5-times-costs checks.

## Data and book

- NSE's daily participant-wise open interest files (`fao_participant_oi_DDMMYYYY.csv`) from
  `nsearchives.nseindia.com`, January 2012 on; their md5s saved. Each file is for the day's close and appears after it.
- **The traded leg:** round 77's Nifty near future, rolled at each expiry, with round 5's costs and a round trip at
  each roll.
- **Next-close execution (rule 1):** a reading from day t's file sets the position from the close of day t+1.
- **Monthly returns** summed by calendar month, beyond the Nifty future's buy-and-hold month with beta fitted on the
  fit years and frozen.

## Grids (fixed now)

- 156 and 158: trailing median of 20 or 60 days; held 1 day or read every 5 days. 4 settings each.
- 157: k = 1 or 5 days, read every k days and held k days. 2 settings.

## Data check (before any fit)

At least 90% of fit-year trading days must have a file with FII and client index futures rows.

## Fit and test

- Fit on months April 2012 (after 60 days of history) to December 2020. A setting qualifies with a Newey-West t of at
  least 2, more than half the calendar years up and at most 10% of months skipped. Each idea freezes its best
  qualifying setting by fit Sharpe, with its beta.
- Before costs on the fit years: a description only.
- Each frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
