# Round 269 plan: the expiry-week unwind of in-the-money stock options before physical settlement

Written and committed before any return was computed for this round, under [`METHOD.md`](METHOD.md) (rules 1 to 5).
Nothing has been looked at so far but the files' layout: both F&O formats print option open interest in shares
(old format: RELIANCE, lot 500, 19 contracts beside an open interest of 51,000; new format: lot 500 printed beside an
open interest of 569,500), so open interest × lot is the printed open interest itself.

## Where the idea comes from (METHOD rule 3)

Rank 7 of the India list in [`IDEA_METHODS.md`](IDEA_METHODS.md), written from reasoning before any look. Since NSE
moved stock derivatives to physical settlement (in stages from July 2018, for every F&O stock from October 2019), a
holder of an in-the-money stock call who keeps it to expiry must take delivery and pay for the shares, and a holder of
an in-the-money put must deliver them. Brokers raise margins on in-the-money positions over the last days and many
square off client positions they cannot fund. Most such holders are traders, not investors who want the shares, so they
sell their in-the-money calls and puts in the last week. The dealers who buy them back are delta-hedged: taking on a
deep in-the-money call (delta near one) they sell about one share (or future) against it, and taking on an in-the-money
put they buy about one. So a stock with much more in-the-money call open interest than put open interest, against its
normal trading, should see net selling from E-4 to E-1, and the reverse for puts. Who pays: option holders who cannot or
will not take delivery, through their hedgers. Why it may survive: the flow is forced and arrives at a known time, but
it is small against most stocks' turnover, twelve events a year with a short history, and stock futures costs are about
0.13% a round trip.

**No test-year result shaped this idea.** It is not built on any earlier round's test.

**Closest tested rounds.** Rounds 57 to 60 (max pain: the strike that minimises option holders' payoff, index and
stock, on the days before expiry); rounds 140 to 143 (stocks with heavy option activity against futures in the expiry
week, Stivers and Sun 2013). Neither uses moneyness or the call-minus-put balance of in-the-money open interest. As
METHOD's screen asks, the fit-year rank correlation of this round's score with round 140's option activity (all
option open interest over all futures open interest) and round 59's max-pain gap is computed on the same signal days
and reported with the fit (a description, not a filter).

**Screen step 4 (Sharpe estimate).** No published study measures this flow in India, so there is no source Sharpe to
halve. Twelve events a year of a three-day hold make a fit-year t of 2 hard to reach unless the effect is large; the
odds are low and the round is run because it uses a column (strike-level moneyness of open interest) no earlier round
has used.

## The bar (METHOD rule 4)

India round 269, **India idea 373**: the bar is **0.05 / 373 = 0.000134**, with the 6-month block bootstrap (20,000
draws) below the same bar and a one-sided p below 0.05 at 1.5 times the costs.

## Windows

- **Fit: expiries October 2019 to December 2020** (15 monthly expiries), not the usual July 2016 start. The mechanism
  needs physical settlement of every F&O stock's options, which NSE completed with the October 2019 expiry; before
  that most stocks were still cash settled, and a mixed sample would blur the effect. **This is a short fit, and it is
  flagged:** 15 months over two calendar years (2019 with three months, 2020 with twelve, including March 2020). A
  setting qualifies only if both years are up.
- **Test: expiries January 2021 to November 2026**, run once, only if a setting qualified and was frozen.

## Data (all on disk)

- NSE's daily F&O bhavcopies in `data/nsefo` (May 2016 to December 2026; about 10% of days missing): stock options
  (strike, call or put, open interest, actual expiry: `FininstrmActlXpryDt` in the new format, `EXPIRY_DT` in the old)
  and stock futures (round 251's `futures()` cache).
- NSE's daily share files in `data/nsecm/cm`, EQ series: the close as printed (round 250's `ohlc250` panel) and the
  number of shares traded (`TOTTRDQTY` in the old format, `TtlTradgVol` in the new), read for this round only and
  cached as `data/india/cmqty269.npz`. No earlier round read the share quantity, so it is read here from the same
  files; the futures volume is not used.

## The rule (fixed now)

**Calendar.** Trading days are the days with a share file (round 250's panel). The monthly stock expiries are the
dates on which stock futures expire (every expiry date of a stock future in round 251's futures cache that is a
trading day). For each expiry day E: the signal day is E−5 (five trading days before E), the position opens at the
close of E−4 and closes at the close of E−1. If E−5 has no F&O file the month has no signal, is flat (return zero) and
is counted as skipped.

**Score, from E−5's F&O file and earlier share files only.** For each stock with a near-month stock future that traded
on E−5 (round 251's `traded`):
- the reference price is the share's close on E−5 as printed (if missing, the near-month future's close on E−5);
- among options expiring on E (actual expiry within 3 calendar days of E), a call is in the money if its strike is
  below the reference price and a put if its strike is above it;
- ITM call OI and ITM put OI are the sums of the open interest (in shares) of those in-the-money calls and puts;
- the denominator is the mean number of shares traded over the 20 trading days ending on E−5 (at least 10 of those
  days with a quantity above zero, else the stock is not scored);
- **score = (ITM call OI − ITM put OI) / 20-day mean shares traded.** A stock is scored only if it has some
  in-the-money open interest (ITM call OI + ITM put OI > 0).

**The book.** With at least 4n scored stocks, **short the n stocks with the largest score and buy the n with the most
negative score** (ties broken by symbol), equal rupees, in the near-month stock futures (those expiring at E), from
the close of E−4 to the close of E−1 (three daily returns: E−3, E−2, E−1). Daily futures returns are round 251's
`futures_returns` (with its corporate-action check against the shares) with days that have no F&O file, and the day
after one, filled from the share returns as round 252's `fill` does. A missing daily return counts as zero and is
counted. With fewer than 4n scored stocks, the month is flat and counted as skipped.

**Return and costs.** The month's return, per rupee of the long side, is the mean three-day return of the n longs less
the mean three-day return of the n shorts, less **2 × 0.131%** (round 251's `round_trip`: STT 0.02%, stamp, fees with
GST and 0.05% slippage each way, charged for a buy and a sale on each side). Months without an expiry event in the
window, or skipped, are zero. Judged as it is (long less short), with no market adjustment.

**Grid:** n = 10 or 20. The frozen setting is the best fit Sharpe among the settings that qualify.

## Data check (before any fit)

At least **12 of the 15 fit expiries** must have an F&O file on E−5 and **at least 40 stocks** with in-the-money
option open interest and a score. If the check fails, the idea is still counted (373) and nothing is fitted.

## Fit, freeze and test

- **Fit** (expiries October 2019 to December 2020): a setting qualifies with a Newey-West t (6 lags) of at least 2 and
  more than half its calendar years up (here: both). The best qualifying Sharpe is frozen in a commit. Before costs on
  the fit: a description only. Also reported: months skipped, missing daily returns, each side alone, and the rank
  correlations named above.
- **Test** (expiries January 2021 to November 2026), once, only for the frozen setting: rule 4 through `pit.judge`
  (positive mean, more than half the years up, Newey-West p and bootstrap p below 0.000134, 1.5 times the costs).
  Reported beside it: twice the costs, 2021 to 2023 and 2024 to 2026 separately, the long and short sides, months up.

## Order of work

1. This plan, committed and pushed.
2. Code (`scripts/round3/r269.py`) and tests (`tests/test_round269.py`), committed and pushed.
3. Data check (`results/round269/data_check.json`), committed and pushed.
4. Fit and frozen setting (`fit.json`, `frozen.json`, `gross.json`), committed and pushed.
5. Test once if something is frozen (`test.json`, `test_idea373.json` with its monthly returns), committed and pushed.

## Amendment 1 (written with the code, before the data check and before any return was computed)

Details the code fixes that the text above left open or that the file layout showed:

- **The signal file** is read with round 9's `file_for`, as rounds 59 and 140 did: `data/nsefo`, or, for a day missing
  there, `data/nseopt`, which holds 253 more full F&O files from May 2016 on (stock futures and stock options). The
  daily futures returns still come from round 251's cache of `data/nsefo` with round 252's fill from the shares.
- **"A near-month stock future that traded on E−5"** is read from the signal file itself (the future expiring within
  3 calendar days of E with contracts traded above zero), not from round 251's `traded` mask, which misses the
  `data/nseopt` days. The stock must also be in round 250's share panel (for its close, quantity and returns).
- **The 20-day mean shares traded** is the mean over the days of the window that have a quantity in the share file,
  with at least 10 of the 20 days above zero.
- The two screen scores: round 140's option activity is all option open interest (every expiry) over all futures open
  interest of the stock on E−5; round 59's max-pain gap is the max-pain strike of the options expiring at E over the
  near future's price, less 1, found only with 5 strikes with open interest above and 5 below.
