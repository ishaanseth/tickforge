# Round 51 plan: selling index options on their last day

Written and committed before this trade was priced on any day. Since 2020, Indian retail traders have bought weekly index options in huge numbers, most heavily on expiry day, and SEBI's studies found most of them lose money. If their buying makes the last day's options dear, a seller who takes the other side for that one day should earn the difference. This round tests that with round 9's data on Nifty and Bank Nifty options.

**What has been seen before.** Round 9 sold weekly straddles at the start of each week, hedged daily, and held them to expiry, on every year from 2016 to 2026. The last day of each week is part of that trade, so the years here were not unseen for it. This round's trade differs: it is opened only at the close before expiry, it holds the options for one day with no hedge, and it pays costs on one entry, so its return is a different number. The fit and test years are kept apart below in the usual way, and the overlap with round 9 is said in the write-up.

## The bar

Rounds 1 to 50 and the fund test made 114 tests. Round 51 adds 1 idea, so **115 tests**, and a rule passes only if, on the test years, its mean monthly return is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 115 = 0.000435**. As in round 9, the return is judged as it is, with no market adjustment (beta fixed at 0); its beta to the Nifty future is reported as a check.

## The idea (115), and its grid

- **The trade:** for each weekly expiry, at the close of the trading day before it, sell the call and the put of the expiring contract at the strike nearest the index close, as round 9 picks them, and hold them to expiry, settled against the index close on expiry day. No hedge. A week counts only if its expiry is at most 10 calendar days after the one before (round 9's rule), so monthly-only expiries are left out. The contract is the one listed on the entry day nearest the expiry day, as in round 9.
- **Costs:** round 9's option charges on the two sold legs, with its slippage (1% of each premium, at least half an index point) and brokerage spread over each index's lot. A short option settled at expiry pays nothing more.
- **Return:** each trade's profit in index points less costs, divided by the index close at entry, summed over the trades that expire in each calendar month, as round 9 did.
- **Grid, 3 points:** Nifty's weekly options, Bank Nifty's weekly options, or both (the average of the two in each month that has both, otherwise the one that has it).

## Data check, fit and test

- **Data check, before the fit:** for each grid point, at most 5% of fit-year weeks may go unpriced for a missing price or a missing index close. A point that fails is dropped and still counted.
- **Fit:** expiries up to December 2020 (Bank Nifty from June 2016, Nifty from February 2019). A point qualifies with a Newey-West t of at least 2, more than half its calendar years up and at most 10% of its weeks unpriced. Among qualifiers, the highest fit Sharpe ratio is frozen in a commit.
- **Test:** expiries January 2021 to December 2026, run once, only if something is frozen. Checks reported with it: twice the costs, 2021 to 2023 and 2024 on separately, and the beta to the Nifty future.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit, and the frozen rule if any, committed.
5. Fit years before costs (description only).
6. Test once, committed as run, if anything was frozen.
7. Write-up.
