# Round 122 plan: timing the Nifty from who holds index options

Written and committed before these rules were run on any years, under [`METHOD.md`](METHOD.md). It reads the
participant-wise open interest files already on disk (`data/nseoi/`, round 14's) and the F&O day files, and downloads
nothing.

## Where the ideas come from (METHOD rule 3)

NSE's evening participant file splits open interest in index options, as well as futures, by clients (mostly retail),
domestic institutions, foreign institutions (FIIs) and proprietary desks. Studies of Indian index options trading
(Agarwal, Ghosh, Prabhala and Zhao 2025, on retail option traders; the 2023 and 2024 SEBI studies of individual F&O
traders' losses) find that retail traders lose on average and FIIs and proprietary desks earn, which suggests that
the side FIIs take in index options carries information and the side clients take is a contrary sign. The same
reasoning in index futures was rounds 14, 79 and 80; no round has read the options columns. Option open interest
counts calls and puts held long and short, so a participant's bullish share here is (calls long + puts short) over all
four, the side of its options book that gains when the index rises. These ideas were not chosen from a test-year
result of this project, so they are new: ideas 211 and 212, each with a real fit.

## The bar (METHOD rule 4)

210 tests so far; round 122 adds 2 ideas, so **212 tests**, and the bar is **0.05 / 212 = 0.000236**, with the
bootstrap and 1.5-times-costs checks.

## Data and book

- The participant files for each trading day (`Option Index Call Long`, `Option Index Put Long`, `Option Index Call
  Short`, `Option Index Put Short` for the FII and Client rows). Each file is for the day's close and appears after it.
- **The traded leg:** round 77's Nifty near future, rolled at each expiry, with round 5's costs and a round trip at
  each roll, built from the F&O day files now on disk (May 2016 on; round 77's own cache, which reached back to 2010,
  is no longer here, so this round keeps its own cache).
- **Next-close execution (rule 1):** a reading from day t's file sets the position from the close of day t+1.
- **Monthly returns** summed by calendar month, beyond the Nifty future's buy-and-hold month with beta fitted on the
  fit years and frozen, exactly as round 79.

## The ideas and grids (fixed now)

- **211. FIIs' option side:** FIIs' bullish share above its trailing median: long the Nifty future; below: short.
- **212. Clients' option side, read the other way:** clients' bullish share above its trailing median: short; below:
  long.
- Each: trailing median of 20 or 60 days; held 1 day, or read every 5 days and held 5. 4 settings each, 8 in all.

## Data check (before any fit)

At least 90% of fit-year trading days must have a file with FII and client index option rows and a priced leg.

## Fit and test

- Fit on months October 2016 (after 60 days of history) to December 2020. A setting qualifies with a Newey-West t of
  at least 2, more than half the calendar years up and at most 10% of months skipped. Each idea freezes its best
  qualifying setting by fit Sharpe, with its beta.
- Before costs on the fit years: a description only.
- Each frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
