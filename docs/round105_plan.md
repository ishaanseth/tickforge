# Round 105 plan: selling index straddles overnight

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads the F&O day
files already on disk and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Muravyev and Ni (2020, "Why do option returns change sign from day to night?") found that US index and stock options
lose much of their value overnight and earn little or even gain during the trading day, so the option seller's
premium is earned from the close to the next open. Later work reports the same day-night split in other markets,
including Indian index options. Round 9 (ideas 54-57) sold straddles from the start of a week to expiry, hedged at
each close; round 51 (idea 115) sold them on the last day only; round 20 (idea 20) split the Nifty's own return into
overnight and intraday. No round has held options only from the close to the next open. This idea did not come from
a result of this project. It is idea 192.

**What has been seen before.** Round 9's straddles were held over nights that fall in the fit and test years used
here, so those years were not unseen for a related trade. This trade differs in when it opens and closes, pays costs
twice a day, and its return is a different number. Fit and test years are kept apart below in the usual way.

## The bar (METHOD rule 4)

191 tests so far; round 105 adds 1 idea, so **192 tests**, and the bar is **0.05 / 192 = 0.000260**.

## Data

NSE's daily F&O files in `data/nsefo/` (May 2016 to December 2026, both file formats), read for Nifty and Bank Nifty
options' open and close and contracts traded, and the near-month index future's open and close.

## The trade (fixed now)

On each trading day t that has a file and whose next file (day t+1) exists, for the index:

- **Options:** the nearest expiry after day t. The strike is the one nearest the near-month future's close on day t.
  The call and the put at that strike must both have traded on day t (contracts above zero, close above zero) and
  traded on day t+1 (an open above zero); otherwise there is no trade that night.
- **Sell** the call and the put at day t's close; **buy them back** at day t+1's open.
- **Hedge:** buy the straddle's Black-76 delta in near-month futures at day t's close (the volatility implied by the
  straddle's close, time to expiry in calendar days over 365) and sell it at day t+1's open. If the near-month future
  expires on day t, the next month's future is used.
- **Costs:** round 9's option charges on each leg at each side (slippage 1% of the premium, at least half an index
  point; exchange and SEBI fees, GST, brokerage of Rs 20 spread over the lot; STT on the sale), round 5's futures
  costs on the hedge.
- **Return:** each night's profit in index points less costs, divided by the future's close on day t, summed over the
  nights in each calendar month.

Grid: Nifty or Bank Nifty, 2 settings.

## Data check, fit and test

Data check: each index must have a trade on at least 80% of fit-year trading days, else it is dropped. Fit: July 2016
to December 2020, with round 9's rule (a Newey-West t of at least 2 and more than half the years up). The best
qualifying setting by Sharpe ratio is frozen and runs once on January 2021 to December 2026, and passes only on rule 4
(mean month above zero, more than half the years up, one-sided p below the bar). Reported with the test: twice the
costs, 2021 to 2023 and 2024 on separately, the beta to the Nifty future, and the worst month.
