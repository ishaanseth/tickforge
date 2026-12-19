# Round 66 plan: three classic signals, fitted on eleven years of stock futures

Written and committed before any rule of this round was run on any years, under [`METHOD.md`](METHOD.md).

## Why a longer fit

Rounds 64 and 65 each qualified on 54 fit months (2016 to 2020) with a t just above 2 and then lost money on 2021 to
2026. A fit that short lets chance through. NSE's daily F&O files go back much further, so round 66 first downloads
them for January 2010 to April 2016 (`scripts/round3/longfo.py`, from `nsearchives.nseindia.com`, which is allowed)
and fits on monthly expiries from February 2010 to December 2020: 131 months instead of 54. The test years stay
January 2021 to November 2026.

## Where the ideas come from (METHOD rule 3)

Three of the most replicated cross-sectional signals, each from its paper, each run on stock futures:

- **130. Momentum:** the share's return over the 12 months to one month before the signal (Jegadeesh and Titman
  1993), as round 52 defined it (idea 116).
- **131. Lottery stocks, avoided:** minus the largest daily share return in the last 21 trading days (Bali, Cakici and
  Whitelaw 2011), as round 15 defined it (idea 76).
- **132. Near the 52-week high:** the share's price over its highest price in the last 252 trading days, from
  round 10's split-adjusted share returns (George and Hwang 2004), as idea 95 asked.

Each was fitted before on 2016 to 2020 only, did not qualify there, and was never run on 2021 on; those fits are
part of the longer fit here and are not new to it. No earlier test on 2021 to 2026 shaped this choice.

## The bar (METHOD rule 4)

129 tests so far; round 66 adds 3 ideas, so **132 tests**, and the bar is **0.05 / 132 = 0.000379** for each, with
the bootstrap and 1.5-times-costs checks.

## The book and grid

Round 10's long-short book of stock futures, entered at the close of the day after each monthly expiry (the close
after the signal) and held to the next expiry, judged beyond the market, with round 10's costs and corporate-action
rule; shared code in `scripts/round3/futbook.py`. Grid for each idea: N = 10 or 20 stocks a side (6 grid points in
all). A month with fewer than 4N stocks counts as zero and as skipped.

## Fit and test

- **Data check first:** each year's count of days, expiry days and stock futures; a year with no monthly expiries or
  fewer than 100 stock futures is reported and stops the round.
- **Fit:** expiries February 2010 to December 2020. A grid point qualifies with a Newey-West t of at least 2, more
  than half its calendar years up and at most 10% of months skipped; for each idea, the qualifying point with the
  highest fit Sharpe is frozen in a commit, with its fit beta.
- **Test:** each frozen rule once on January 2021 to November 2026 under rule 4.
