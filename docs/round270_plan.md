# Round 270 plan: delta-hedged stock straddles sorted by idiosyncratic volatility

Written and committed before any return was computed for this round, under [`METHOD.md`](METHOD.md) (rules 1 to 5).
Nothing has been looked at so far but the files' layout (both F&O formats print a close, a settlement price and the
contracts traded for every stock option strike) and the time it takes to read them.

## Where the idea comes from (METHOD rule 3)

Rank 6 of the India list in [`IDEA_METHODS.md`](IDEA_METHODS.md). Cao and Han (*Cross section of option returns and
idiosyncratic stock volatility*, Journal of Financial Economics 2013) found that delta-hedged equity option returns
fall with the underlying stock's idiosyncratic volatility: in US stocks from 1996 to 2010, a long-short portfolio that
buys delta-hedged options on low-volatility stocks and sells them on high-volatility stocks earned on the order of 1%
of the option's price a month before trading costs, after controls for the volatility gap, size and others. Their
reading: option dealers hold net short positions in stock options and must charge more for options that are hard to
hedge, and a stock's idiosyncratic risk is the part a dealer's hedge cannot remove; investors with lottery-like tastes
also overpay most for options on the most volatile names. Who pays: buyers of options on volatile stocks, to the
dealers (and to anyone else willing to stand in their place). Why it may survive: the dealer's capital and hedging
risk are real, and the spread on options of volatile stocks is wide.

**No test-year result shaped this idea.** It comes from the paper, not from any earlier round's test.

**How it differs from the closest tested rounds.** Rounds 12, 13, 65, 109, 113, 123 and 248:

- 12, 13, 109, 123, 248 sell straddles or strangles on one side only (the most open interest, the dearest options,
  past losers, outside results months); 12's `vol_gap` is long-short but sorted on realised minus implied
  volatility, not on idiosyncratic volatility.
- 65 sorted stock futures (not options) on the same idiosyncratic volatility.
- 113 traded stock futures on implied volatility against its own year.

This round is long-short in options, sorted on idiosyncratic volatility, buying the straddles of the calmest stocks and
selling those of the most volatile, delta-hedged daily with that day's implied volatility. As METHOD's screen asks, the
fit-year rank correlation of the signal with round 12's `dearest` signal (at-the-money implied volatility) and with
round 12's `vol_gap` signal (realised minus implied volatility) is computed on the same signal days and reported with
the data check (a description, not a filter).

**Screen step 4 (Sharpe estimate).** The paper reports the spread before trading costs, with large t-statistics, but
no after-cost Sharpe. Taking a rough yearly Sharpe near 1 before costs and halving it gives about 0.5, well below the
bar's Sharpe of about 1.5. With a straddle's legs costing 1% of premium or Rs 0.5 a share each way, the odds are
low. The round is run because the coordinator assigned it from the ranked list.

## The bar (METHOD rule 4)

India round 270, **India idea 374** (ideas 374 to 376 are assigned to this batch, so N = 376): the bar is
**0.05 / 376 = 0.000133**, with the 6-month block bootstrap (20,000 draws) below the same bar and a one-sided p below
0.05 at 1.5 times the costs.

## Windows

- **Fit: expiry months July 2016 to December 2020.**
- **Test: expiry months January 2021 to November 2026**, run once, only if a setting qualified and was frozen.

## Data (all on disk)

- Round 10's context (`r10.load10`): the days with an F&O file (May 2016 to December 2026), each day's stock futures,
  the next-expiry stock options on each monthly expiry day, the share returns of every F&O symbol (round 10's
  `cash10.pkl`) and Nifty futures' daily excess return (round 10's market series).
- Round 12's option book (`opts12.pkl`): every stock option of the period's expiry on each period's entry day and exit
  day (close, settlement price, contracts traded).
- New for this round, read from the same F&O files (`data/nsefo`, gaps from `data/nseopt` via round 9's `file_for`) and
  cached as `data/india/legs270.pkl`: on each day strictly between a period's entry and exit, the call and put of the
  period's expiry at each universe stock's entry strike (close, settlement price, contracts traded).

## Periods and timing (METHOD rules 1 and 2)

Round 12's periods: the **signal day** is a monthly expiry day (round 10's: at least ten stock futures expiring that
day traded); the **entry** is the close of the next file day; the **exit** is the close of the file day before the
next monthly expiry, so no position is ever held into physical settlement. The return is booked to the month of that
next expiry.

## The signal (fixed now)

On each signal day, for every F&O stock: **idiosyncratic volatility** = the standard deviation of the residuals of an
ordinary regression of the stock's daily share returns on Nifty futures' daily returns over the 60 file days ending on
the signal day (round 65's `idio_vol`, with 60 days; at least 48 of the 60 returns must be present). Only data up to
the signal day's close.

**Universe** (on the signal day only): F&O stocks with an idiosyncratic volatility and an at-the-money straddle priced
on the signal day, that is, a call and a put of the next monthly expiry at the strike nearest the period future, both
traded that day with a close above zero (round 10's signal-day options).

## The book (fixed now)

- Sort the universe on idiosyncratic volatility into Q groups. **Sell** the straddle of every stock in the top group
  (most volatile) and **buy** the straddle of every stock in the bottom group (calmest), at the entry close.
- **Straddle**: round 12's: at the entry close, the call and put of the period's expiry at the strike nearest that
  day's period future, both traded with a positive close (round 12's `atm_pair`). A stock whose straddle cannot be
  priced at entry, or whose future has a corporate-action jump in the period (round 12's `path` rule), is left out of
  its group that period.
- **Weights: equal notional.** One straddle per rupee of the future's entry price in every name, the same on each
  side (equal premium weighting is not used). **Return convention:** each stock's straddle-plus-hedge profit is divided
  by the future's entry price; the month's return is the mean over the short group plus the mean over the long group,
  so it is the return per rupee of notional (spot × lot) held on each side of the book.
- **Daily delta hedge**: at the entry close and every following close up to the day before the exit, hold
  futures against the straddle's delta: straddle delta = 2·N(d1) − 1 from Black-76 with that close's period future,
  the entry strike, calendar time to expiry / 365 and **that day's implied volatility**. That day's implied volatility
  is solved from the straddle's value that day (each leg at its close if it traded with a positive close, else its
  settlement price); on the entry day from the entry closes. If a day's legs cannot be valued, or the straddle's value
  is not above its intrinsic value, or the solved volatility is outside 1% to 300%, the previous day's volatility is
  kept. The hedge is closed at the exit close.
- **Exit**: both legs closed at the exit close: each at its close if it traded with a positive close, else its
  settlement price, else its intrinsic value against the future (round 12's `exit_value`).
- **Flat periods**: a period is flat (return 0) if the universe has fewer than 60 stocks or either group has fewer
  than half of its names priced.

## Costs (fixed now)

- **Options**, per leg per order, in rupees a share (round 7 and 9's charges): STT 0.15% of premium on a sale, stamp
  0.003% of premium on a purchase, NSE's 0.03553% and SEBI's Rs 10 a crore of premium, brokerage of Rs 20 an order
  spread over Rs 10 lakh of notional as in round 12 (stock lot sizes are not printed in the old files), GST of 18% on
  the fees and brokerage, and **slippage of the larger of 1% of premium and Rs 0.5 a share** (round 7 and 9's 0.5
  point, read as Rs 0.5 for a stock option). Charged on opening and on closing every leg.
- **Futures hedge**: round 251's `round_trip` (STT 0.02%, stamp, NSE, SEBI, brokerage, GST and 0.05% slippage each
  way), half of it per unit of notional traded, charged on every change in the hedge and on closing it.
- 1.5 and 2 times the costs scale every charge and the slippage alike. "Before costs" sets all of them to zero.

## Grid (fixed now)

Q = 5 (quintiles) or 3 (terciles). **2 settings.**

## Data check (before any fit)

On the fit periods, count each signal day's universe (stocks with an idiosyncratic volatility and both straddle legs
priced). The round goes on only if **at least 60 stocks** are in the universe on **at least 90%** of fit signal days,
and, for each setting, at most 10% of fit periods are flat. Reported alongside: the share of hedge days on which a
day's volatility could not be solved and the previous one was kept, the share of exit legs valued on settlement price or
intrinsic value, and the rank correlations described above.

## Fit and test

- Fit on the fit window. A setting qualifies with a Newey-West t (6 lags) of at least 2 on the monthly return beyond
  the market (round 12's convention: the book minus its fit-year beta times Nifty futures' excess return over the same
  period), more than half the calendar years up and at most 10% of periods flat. Among qualifying settings, the higher
  fit Sharpe is frozen with its beta. If none qualifies, the round stops with no test.
- Described with the fit, not chosen by it: the fit before costs, the long and short sides alone, and the option legs
  and the hedge apart.
- The frozen rule runs once on the test window and passes only on rule 4 (`pit.judge`). Reported beside: twice the
  costs, the halves January 2021 to December 2023 and January 2024 to November 2026, the long and short sides, and
  the return before costs.

## Amendments

None yet. Amendments may be made only before the fit, and are written here.
