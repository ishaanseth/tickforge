# Round 250 plan: holding liquid shares only during the session, picked by a model trained on earlier years

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md) (rules 1 to 5, and 1b for
trades at the next open) and the approach in [`NEW_SEARCH.md`](NEW_SEARCH.md). It reads only NSE's daily share files
already in `data/nsecm/cm/`, kept as `data/india/ohlc250.npz` by `scripts/round3/ohlc250.py`, and downloads nothing.

## Where the idea comes from (METHOD rule 3)

- Lou, Polk and Skouras (2019, "A tug of war: overnight versus intraday expected returns") found that the part of a
  share's return earned during the session and the part earned overnight each persist across days, in opposite
  directions for many signals. Heston, Korajczyk and Sadka (2010) found that returns over the same part of the day
  repeat from day to day.
- Gu, Kelly and Xiu (2020) found that a model fed many ordinary price and volume measures at once predicts the
  cross-section of returns better than any one of them.
- My own reasoning: a position opened in NSE's opening auction and closed at the same day's close pays the
  intraday STT of 0.025% on the sale only, a quarter of one leg of a delivery trade, and India allows intraday short
  sales of shares. So a daily long-short book of shares held only during the session is practical in India, and a
  daily book has the breadth a high Sharpe ratio needs.

No earlier round held shares only during the session. Rounds 28, 131 and 179 used opens to build monthly signals
for stock futures; round 105 held index straddles overnight. The measures below are the price and volume measures
of Gu, Kelly and Xiu that the share files allow, plus the overnight and session split of Lou, Polk and Skouras. The
list is fixed here from those papers. It was not picked from any earlier round's test, and it includes measures that
earlier rounds tried and that failed. The model learns its weights only from years before the one it predicts.

So this is **idea 340**, with a real fit.

## The bar (METHOD rule 4)

339 tests so far; round 250 adds 1 idea, so **340 tests**, and the bar is **0.05 / 340 = 0.000147**, with the
6-month block bootstrap and the 1.5-times-costs check.

## Universe (each day t, from that day's files only)

The 200 EQ-series shares with the highest median rupees traded over the 60 trading days ending at day t, among
those with a close on at least 55 of those days and a close of at least ₹20 on day t.

## Measures (each day t, from files up to day t)

With o, h, l, c the open, high, low and close, p NSE's previous close on the same day's line, session return
c/o − 1, overnight return o/p − 1 and daily return ln(c/p):

1. session return on day t; mean session return over the last 5, 21 and 63 days;
2. overnight return on day t; mean overnight return over the last 5, 21 and 63 days;
3. daily return on day t; summed daily returns over the last 5 and 21 days; summed daily returns from day t − 251
   to t − 21;
4. standard deviation of daily returns over 21 days; largest daily return over 21 days;
5. ln(h/l) on day t and its mean over 21 days; (c − l)/(h − l) on day t and its mean over 5 days;
6. ln of rupees traded on day t over its 60-day median; the same for the number of trades;
7. ln of the 60-day median rupees traded; mean of |daily return| per crore traded over 21 days; ln(c);
8. ln of c over the highest close of the last 252 days.

Each day every measure is turned into its cross-sectional rank, scaled to −0.5 to 0.5; a missing value becomes 0.

## Target and model

- Target: the session return on day t + 1, clipped to ±20%, minus that day's mean over the universe.
- Model: the average of two predictions, each standardised across the day's shares: a ridge regression (penalty 1.0
  on the 24 ranked measures) and LightGBM (300 trees, 31 leaves, learning rate 0.05, at least 500 rows a leaf, rows
  sampled at 0.5 and measures at 0.8 for each tree, seed 250). These settings are fixed here and are not tuned.
- Retrained each January on every day from October 2008 whose target day falls before that January, and used for
  that calendar year only.

## The book

- At day t's close, rank the universe by the prediction. At day t + 1's open buy the N highest and sell the N lowest
  in equal rupees; close both at day t + 1's close. A share with no open or close on day t + 1 earns nothing and
  costs nothing.
- Return per rupee of the long side: mean session return of the longs minus that of the shorts, after costs. A
  month's return is the sum of its days.
- Costs per rupee traded, today's NSE intraday equity charges plus slippage. Buy: exchange 0.00297%, SEBI 0.0001%,
  stamp duty 0.003%, brokerage 0.01%, GST 18% on exchange, SEBI and brokerage, slippage 0.02%. Sell: STT 0.025%,
  exchange, SEBI, brokerage, GST as on the buy, slippage 0.02%. About 0.099% for each round trip, so about 0.20% a
  day for the long and the short together. The open is taken as obtainable: for most of these shares it is the price
  of NSE's pre-open call auction, and where it is the first trade the slippage allowance has to cover it. The close
  is NSE's average of the last half hour, which a half-hour average-price order matches.

**Grid:** N of 10, 20 or 40. 3 settings, one idea.

## Data check (before any fit)

On at least 90% of the fit-year trading days, at least 150 of the day's universe have both an open and a close on
the next day.

## Fit and test

- Fit on target days from January 2011 to December 2020 (each year predicted by a model trained only on earlier
  years). A setting qualifies with a Newey-West t of at least 2 and more than half the calendar years up; the best
  qualifying Sharpe ratio is frozen.
- Before costs on the fit years: a description only.
- The frozen setting runs once on January 2021 to November 2026, with the model retrained each January as above, and
  passes only on rule 4.

## Amendment 1 (before the data check and the fit)

- The list above has 24 measures, not 21 as the model line first said.
- NSE's previous close on each line is not adjusted for splits and bonus issues, so it is divided by round 8's
  split and bonus ratios (Yahoo's events, matched by round 8's `apply_splits`) on their ex-dates. Any remaining day
  with an overnight, daily or session move beyond ±40% in log terms has that move treated as missing in the measures
  and in the target, as a corporate action the events missed.
