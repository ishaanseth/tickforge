# Round 107 plan: uncertainty about a share's volatility

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It rereads the F&O day
files already on disk and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Baltussen, van Bekkum and van der Grient (2018, "Unknown unknowns: uncertainty about risk and stock returns") measured
how much a stock's at-the-money implied volatility moves from day to day, relative to its level (the volatility of
volatility), and found that stocks with high volatility of volatility earn lower returns in the following month, beyond
size, value, momentum and the level of volatility itself. Round 63 (idea 127) scored shares by the change in implied
volatility over a month, round 64 (idea 128) by realised less implied, round 65 (idea 129) by idiosyncratic volatility,
and round 102 (idea 189) tried the term slope; no round has measured how unsteady implied volatility is. This idea did
not come from a result of this project. It is idea 194.

## The bar (METHOD rule 4)

193 tests so far; round 107 adds 1 idea, so **194 tests**, and the bar is **0.05 / 194 = 0.000258**.

## Data

NSE's daily F&O files in `data/nsefo/`, read on every trading day for each stock's futures closes and its stock
options' closes and contracts traded, kept in `data/nsefo/ivol107.pkl` as one implied volatility a share a day.

## The score (fixed now)

- **Daily implied volatility:** on each trading day, for each share, the stock options of the nearest expiry at least 7
  calendar days away; the strike nearest the share's near-month future close; the call and the put at that strike must
  both have traded that day with a close above zero. The volatility is the Black-76 volatility of the straddle's close
  against that future's close, with time in calendar days over 365. Otherwise the share has no value that day.
- **Score at each monthly expiry day t:** over the 20 trading days ending at t, the standard deviation of the daily
  changes in implied volatility divided by its mean level, needing at least 15 values (so at least 14 changes, each
  between two consecutive trading days that both have a value). Buy the lowest scores, sell the highest.

**The book:** round 10's monthly long-short stock-futures book, entry at the close after the expiry, beyond the
market. Grid: 10 or 20 shares a side, 2 settings.

## Data check, fit and test

At least 4 times N scored shares in every fit month, with no more than 10% of months short (else that N is dropped);
fit on monthly stock expiries July 2016 to December 2020 with the usual qualifying rule; a frozen rule runs once on
January 2021 to November 2026 and passes only on rule 4.
