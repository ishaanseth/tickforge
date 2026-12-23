# Round 268 plan: selling stocks dropped from the F&O segment

Written and committed before any return was computed, under [`METHOD.md`](METHOD.md). The only things looked at so
far are the layout of the stock-futures cache `data/india/fut251.pkl` (symbol, expiry, close, contracts per F&O day)
and, on four days, how many symbols carried which expiry months. No price, return or event list has been looked at.

## Where the idea comes from (METHOD rule 3)

Agrawal, Subramanyam, Tantri and Thirumalai (ISB, 2015,
https://eprints.exchange.isb.edu/468/1/Agrawal_Subramanyam_Tantri_Thirumalai_2015.pdf) study stocks that NSE drops
from the F&O segment and find a fall of about 4% around the exclusion with no reversal over the next 120 days. The
mechanism: when a stock leaves F&O, cash-futures arbitrage and leveraged futures holders must unwind by the last
expiry (physically settled since 2018 to 2019), the stock loses its cheapest short-selling route and much of its
retail attention and liquidity, and the stocks dropped are the ones that failed SEBI's size and liquidity tests, often
after a fall. Index funds and arbitrage desks cannot hold them as hedged positions any more, so selling pressure can
continue after the announcement. It is idea 5 of the India list in [`IDEA_METHODS.md`](IDEA_METHODS.md), taken from
that paper, not from any test-year result of this project.

Closest rounds: 83 and 137 (new F&O entrants, sold), 36 (the F&O ban). None traded F&O exits. This round's exits are
the mirror image of 83 and 137 in timing but a different set of stocks and a different cause.

**Screening (section 3 of the playbook), written honestly before any look.** Our detection comes after NSE's
announcement (the first expiry with no new contract), so part of the paper's 4% is gone before we trade. If about
2% to 3% of drift is left over the remaining one to two months, with roughly 10 to 25 exits a year that cluster on
a few dates, the book is in cash much of the time and its Sharpe is likely well under 1, and under the bar's 1.5
after halving. The odds of a pass are low; the round is run because it is the next ranked idea and costs little.

## The bar (METHOD rule 4)

India idea 372, N = 373: **0.05 / 373 = 0.000134**, with the 6-month block bootstrap and the 1.5-times-costs check.

## Data and timing (rules 1 and 2)

- **Stock futures**: round 251's cache of NSE's F&O bhavcopies, `r251.futures()` (stock futures only, so index
  derivatives are left out by construction), May 2016 to December 2026, about 10% of days missing. "Available files"
  are the F&O days in that cache.
- **Share calendar and stock-leg returns**: `r251.share_returns()` and `r251.futures_returns()` exactly as round 251
  uses them: the held contract is the nearest one expiring after the previous file day, rolled at an expiry close; a
  missing file day is bridged by measuring the next day's return from the last available close; a futures return more
  than 5% away from the share's own return that day is replaced by the share return (corporate actions).
- **Nifty future**: the NIFTY index future (FUTIDX / IDF rows) parsed from the same zips by this round's own parser
  into `data/india/nifty268.pkl`, and turned into daily returns on the share calendar by the same rule (nearest
  contract expiring after the previous file day, rolled at an expiry close, gaps bridged).
- Carry is not modelled separately: as in round 251, futures returns already include the basis.

### Detecting an exclusion (point in time)

For each available file day d, with p the previous available file day:

1. Each symbol's **expiry months** on d are the months (yyyymm) of its listed stock-futures contracts, any close or
   volume (a listed contract counts even if it did not trade). Months, not dates, so that NSE's moves of the expiry
   weekday (2025) do not look like new contracts.
2. The market's **far month** F(d) is the largest expiry month that at least half of the symbols listed on d carry.
3. A **new far month** appears on d when F(d) > F(p).
4. A symbol s is a **candidate** on such a day d if on p it carried F(p) (it had the full set the day before, so a
   stock already being dropped is not counted again a month later), and on d it is listed with at least one contract
   but has no contract in month F(d).
5. **Persistence**: s must also be listed, and still carry no contract in month F(d), on the next two available file
   days after d. The third of these three consecutive available files is the **detection day D**; the event is known
   at D's close and uses no file after D. A missing file never creates an event: missing days are simply not
   available files, and a one-day gap in one symbol's rows cannot pass three consecutive files.
6. A symbol is detected at most once per exclusion; it can be detected again only after it again carries a far month
   (rule 4 needs it to carry F(p)).

### The trade

- **Entry** at the close of t1, the first share-calendar day after D that has an F&O file (rule 1: the day after the
  signal day, at its close). The position earns returns from the next share-calendar day on.
- **Stock leg**: short the stock's held futures contract (round 251's nearest-contract rule, which is the nearest
  remaining contract, rolled to the next remaining one at an expiry close).
- **Exit** at the close of X, the first share-calendar day on or after the latest expiry the stock had listed on D
  (its last contract; it gets no new ones). The event is live on share-calendar days t1 < k <= X. If t1 >= X, there is
  no trade.
- **Hedged setting**: also long the Nifty future in equal notional to the short stock leg.
- **Book**: on each day, every live event has weight 1 / n (n live events); with none live, the book is in cash
  (return 0). Daily book return = sum over live events of w x (-r_stock) (+ W x r_nifty when hedged, where W = 1 while
  any event is live). A missing stock-leg return on a live day (no file, or the contract gone early) counts as 0 for
  that event; the data check reports how often.
- **Costs**: round 251's futures round trip `r251.round_trip()` (0.131%), half on each opening or closing trade. A
  trade made at the close of day k is charged on day k: half a round trip on the change in each event's weight
  between day k and day k + 1 (entries, exits and the trims when events join or leave), a full round trip on an
  event's weight when its stock leg rolls at an expiry close on day k and the event is live on day k + 1; for the
  hedged setting, half a round trip on the change in W and a full round trip when the Nifty future rolls on day k with
  the book live on days k and k + 1. (Round 251 charged no roll costs; charging them here is stricter.)
- **Months**: daily book returns compounded into calendar months with `r3common.monthly`.

**Grid**: unhedged or hedged. 2 settings.

## Data check (before any fit)

At least **30 events** with D in July 2016 to December 2020 whose stock leg has at least one finite futures return on
a live day. Also reported: events per year, the share of live event-days with a missing stock-leg return, the median
number of live events on days with any, and the share of fit days with any event live. If fewer than 30, the round
stops with no fit (the idea is still counted).

## Fit and test

- Fit on July 2016 to December 2020 (days 20160701 to 20201231). A setting qualifies with a Newey-West t (6 lags) of
  at least 2 and more than half the calendar years up; the qualifying setting with the best fit Sharpe is frozen.
  Before-cost fit results are saved beside it as a description.
- Described, not chosen by: each leg's own return (stock leg and Nifty leg), the mean event return from entry to exit,
  and the median 120-share-day return before D of the event stocks against that of all stocks with futures on the
  same days (the past-loser check of rounds 38, 52 and 121).
- The frozen setting, if any, runs once on January 2021 to November 2026 (days 20210101 to 20261130) and passes only
  on rule 4. Twice the costs, the two halves of the test and the two legs are reported. If nothing qualifies, nothing
  is tested.

## Files

`scripts/round3/r268.py` (stages `nifty`, `check`, `fit`, `test`), `tests/test_round268.py`, `results/round268/`
(`data_check.json`, `fit.json`, `gross.json`, `frozen.json`, and `test_exclusion.json` if a test runs).
