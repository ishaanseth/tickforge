# Round 114 plan: selling index straddles at the open of expiry day

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 105's
cache of the F&O day files and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Agarwal, Ghosh, Prabhala and Zhao (2025) found that retail traders make up about 42% of index option volume on
expiry days in India, mostly buying short-dated options, and lose on them; same-day options in the US also earn their
sellers a premium (Beckmeyer, Branger and Gayda 2023, on 0DTE options). **This idea was chosen after rounds 51 and
105**: round 51 (idea 115) sold the straddle at the close before expiry and held it to settlement, and round 105
(idea 192) found the overnight hold earned about 3% a year before costs. This round holds only the expiry day itself,
from its open to settlement, so the years are not unseen for related trades; it is counted as a new test. It is idea
201.

## The bar (METHOD rule 4)

200 tests so far; round 114 adds 1 idea, so **201 tests**, and the bar is **0.05 / 201 = 0.000249**.

## The trade (fixed now)

On each day that is the expiry day of the index's nearest options (from round 105's cache):

- **Strike:** the one nearest the near-month future's open that day (the future expiring that day where it trades,
  else the next).
- **Sell** the call and the put at that strike at the day's open price (both must have an open above zero); they
  settle that day against the future's close (the index's settlement price on expiry).
- **Costs:** round 9's option charges on the two sold legs (slippage 1% of each premium, at least half an index point;
  fees, GST, brokerage over the lot; STT on the sale), as round 51 charged them; a short option settled at expiry pays
  nothing more. No hedge.
- **Return:** each trade's profit in index points after costs, over the future's open, summed by calendar month.

Grid: Nifty or Bank Nifty, 2 settings.

## Data check, fit and test

Data check: a trade on at least 80% of the index's fit-year expiry days, else that index is dropped. Fit: July 2016 to
December 2020, round 9's qualifying rule (a Newey-West t of at least 2 and more than half the years up). The best
qualifying setting by Sharpe ratio is frozen and runs once on January 2021 to December 2026 and passes only on rule 4.
Reported with the test: twice the costs, 2021 to 2023 and 2024 on separately.
