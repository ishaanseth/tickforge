# Round 261 plan: four intraday setups on Nifty and Bank Nifty futures, from one-minute bars

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md) and
[`NEW_SEARCH.md`](NEW_SEARCH.md). This round belongs to the India search (it counts toward the India bar; the crypto
search keeps its own count).

## Data

One-minute bars of the Nifty and Bank Nifty indexes and their near-month futures (`NIFTY`, `NIFTY_F1`, `BANKNIFTY`,
`BANKNIFTY_F1`) from the public repository github.com/aeron7/nifty-banknifty-intraday-data (commit `906fc23`, January
2008 to February 2023), whose README offers it for backtesting. It has no licence file; tickforge reads a local clone
and keeps only its own extracts out of the repository (`scripts/round3/minute261.py`, `data/minute261/`). Bars are
stamped with their end minute (09:16 is 09:15 to 09:16). Its source is not named, so the data check compares it with
round 5's Yahoo closes.

## Where the ideas come from (METHOD rule 3)

At his request: the intraday setups Indian trading influencers teach, which daily bars could not test (round 255), and
one from a paper. No earlier round had minute bars of Indian markets.

1. **Opening range breakout (15 minutes):** the high and low of the bars to 09:30; after 09:30 buy the future at the
   first touch of the range's high or sell at the first touch of its low, close at the 15:15 bar's close.
2. **VWAP at 10:00:** at the 10:00 bar's close, buy the future if it is above its volume-weighted average price since
   the open (typical price (high + low + close) / 3), sell if below; close at the 15:15 bar's close.
3. **Gap fade:** if the index's 09:20 close is at least 0.3% above (below) its previous day's last close, sell (buy)
   the future at the 09:20 close; close when the index trades back to the previous close (at that bar's close), or at
   the 15:15 bar's close.
4. **Market intraday momentum** (Gao, Han, Li and Zhou 2018, "Market intraday momentum"): the sign of the index's
   move from the previous day's last close to the 09:45 close sets the future's position from the 15:00 bar's close to
   the day's last bar.

Nothing here was chosen from any test-year result. These are **ideas 359 to 362**, with real fits.

## Fills (no fill at an opening price)

- No setup trades on the first bar of the day. A stop entry fills at the level, or at the open of the first later bar
  that opens beyond it. If one bar reaches both levels of the opening range first, both trades are booked (the worst
  case). Other entries and exits are at bar closes.
- Costs per round trip: round 255's (STT 0.02% on the sale, stamp duty 0.002%, fees with GST, slippage 0.02% each way
  for the Nifty and 0.03% for Bank Nifty). A day's return is its trade's return on the entry price; a month's is the
  sum of its days.

**Grid:** the index (Nifty, Bank Nifty), for each idea. 8 settings, 4 ideas.

## The bar (METHOD rule 4)

358 India tests so far; round 261 adds 4 ideas, so **362 tests**, and the bar is **0.05 / 362 = 0.000138**, with the
6-month block bootstrap and the 1.5-times-costs check.

## Data check (before any fit)

For each index, on at least 95% of fit-year days the future and the index each have at least 360 bars, and the index's
last close is within 0.5% of round 5's Yahoo close. An index that fails is dropped.

## Fit and test

- Fit on January 2011 to December 2020. For each idea an index qualifies with a Newey-West t of at least 2 and more
  than half the calendar years up; the better qualifying Sharpe ratio is frozen.
- Before costs on the fit years: a description only.
- The data end in February 2023, so each frozen idea runs once on **January 2021 to February 2023**, the test years
  this data has, and passes only on rule 4 with the same bar.
