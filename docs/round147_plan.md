# Round 147 plan: following proprietary desks in index futures

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

SEBI's studies of equity-derivative traders (January 2023 and September 2024) found that individual traders lose
heavily while proprietary traders and FIIs earn, which suggests that proprietary desks are better informed about the
index's short-run path. NSE publishes each day how many index futures each participant group (clients, DIIs, FIIs and
proprietary desks) holds long and short. Round 79 used FIIs' and clients' index-futures positions and round 122 their
index-option positions; no round has followed proprietary desks. This idea was not chosen from a test-year result of
this project, so it is idea 237, with a real fit.

## The bar (METHOD rule 4)

236 tests so far; round 147 adds 1 idea, so **237 tests**, and the bar is **0.05 / 237 = 0.000211**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- NSE's participant-wise open interest files already in `data/nseoi/` (January 2012 on): the "Pro" row's index
  futures long and short contracts. Long share = long / (long + short).
- Round 5's daily Nifty futures book on Yahoo's Nifty data (`r5common.close_to_close`), with round 138's roll costs.
- A reading from day t's file is read after day t's close and traded at the close of day t + 1 (rule 1).

## The signal (fixed now)

**Up** when the pros' long share on day t is above the median of the previous 250 file days (at least 200 of them),
**down** when below. Read every H file days; the position is +1 when up and -1 when down until the next reading.

## The book

Long or short the Nifty future as above, judged beyond the market with the fit-year beta, frozen.

**Grid:** H = 5 or 20 days. 2 settings.

## Data check (before any fit)

At least 90% of fit days must have a reading, or the round stops.

## Fit and test

- Fit on April 2013 to December 2020 (the first year of files sets up the median). A setting qualifies with a
  Newey-West t of at least 2, more than half the calendar years up and at most 10% of months without a reading; the
  best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
