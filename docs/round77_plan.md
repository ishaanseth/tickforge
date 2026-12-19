# Round 77 plan: timing the index from futures and options positioning

Written and committed before these rules were run on any years, under [`METHOD.md`](METHOD.md), on NSE's daily F&O
files from 2010.

## Where the ideas come from (METHOD rule 3)

Rounds 63 to 76 ranked stock futures against each other. This round moves to the two big index futures, Nifty and
Bank Nifty, and times them with three positioning readings that Indian F&O traders watch every day and that brokers'
research notes print as signals. None was chosen from any result of this project: no earlier round looked at index
open interest by day, and the fit years 2010 to 2020 have not been used for index timing from F&O files. So they are
three new ideas (151 to 153), and their fit is a real fit.

- **151. Put-call ratio.** The total open interest of an index's puts over its calls, across all expiries. Traders read
  a high ratio as put sellers expecting support, so a bullish sign. The book is long the index future when the ratio
  is above its own trailing median and short when below.
- **152. Open-interest build-up.** On each day, the index future's price change and the change in total futures open
  interest across expiries. Price up with open interest up ("long build-up") is read as new buyers: long. Price down
  with open interest up ("short build-up") is read as new sellers: short. Falling open interest (covering or
  unwinding): flat.
- **153. Rollover.** Near each monthly expiry, the share of futures open interest already in the next month's
  contract. A high share means positions are being carried forward. The book takes the series' own direction (long
  if the near future rose since the previous monthly expiry, short if it fell) for the next month when the rollover
  share is above its trailing median of the last 12 expiries, and is flat otherwise.

## The bar (METHOD rule 4)

150 tests so far; round 77 adds 3 ideas, so **153 tests**, and the bar is **0.05 / 153 = 0.000327**, with the
bootstrap and 1.5-times-costs checks.

## Data and returns

- NSE's daily F&O files from January 2010 (rounds 9 and 66), Nifty and Bank Nifty rows only: each future's expiry,
  close, settlement price and open interest; each option's expiry, call or put and open interest. Open interest is
  compared only with open interest of the same kind of contract, so the files' units do not matter.
- **The traded leg:** the near future, rolled at each expiry's close into the next month's (on its expiry day the
  near future is settled at its settlement price). Its daily return is the close-to-close change of the contract held.
- **Next-close execution (rule 1):** a reading built from day t's file sets the position held from the close of day
  t+1. Costs: round 5's per-side costs for each change in position, and one round trip at each roll while a
  position is held.
- **Monthly returns:** each index's daily net returns summed by calendar month; the two indexes averaged.
- **Beyond the market:** each index's months minus beta times its own near future's buy-and-hold month, with beta
  fitted on the fit years and frozen, so a book that is only long a rising market earns nothing.

## Grids (all fixed now)

- 151: trailing median over 20 or 60 days; position held 1 day or 5 days (a reading every fifth day). 4 settings.
- 152: open-interest change threshold 0% or 2% (smaller changes count as flat); held 1 or 5 days. 4 settings.
- 153: rollover read 1 or 3 trading days before the monthly expiry. 2 settings.

## Data check (before any fit)

At least 90% of fit-year trading days must have both indexes' futures and options readings, and at least 120 monthly
expiries for 153. If not, the round stops there.

## Fit and test

- Fit on months February 2010 (March 2011 for settings needing a year of history; 153 needs 12 expiries) to December
  2020. A setting qualifies with a Newey-West t of at least 2, more than half the calendar years up and at most 10% of
  months skipped. Each idea freezes its best qualifying setting by fit Sharpe, with its beta.
- Before costs on the fit years: a description only.
- Each frozen rule runs once on January 2021 to November 2026 and passes only on rule 4: positive mean, more than half
  the years up, Newey-West and block-bootstrap p below 0.000327, and p below 0.05 at 1.5 times the costs.
- Rules that did not qualify are not tested.
