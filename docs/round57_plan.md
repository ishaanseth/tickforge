# Round 57 plan: index prices pulled toward "max pain" before expiry

Written and committed before any option open interest was read for this round or any rule was run. Option sellers, who are mostly large traders in India, lose least if the index settles at the strike where option buyers' total payout is smallest ("max pain"). Prices of optioned stocks are known to cluster at strikes on expiry days in the US, through the hedging of option positions (Ni, Pearson and Poteshman 2005; Avellaneda and Lipkin 2003), and Indian traders watch max pain closely. If the pull is real, the index should drift toward max pain in the last days before each expiry. This round buys or sells index futures toward it.

**What has been seen before.** Index options have been used for selling straddles and for put-call ratios (rounds 7, 9, 26), and an expiry-day reversal was tried (idea 66). Option open interest by strike has not been used, and no max pain has been computed on any years.

## The bar

Rounds 1 to 56 and the fund test made 120 tests. Round 57 adds 1 idea, so **121 tests**, and a rule passes only if, on the test years, its mean monthly return is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 121 = 0.000413**. The return is judged **as it is**: the book is long or short index futures, so there is no market adjustment.

## The idea (121), and its grid

- **Data:** NSE's daily F&O files (already downloaded for rounds 9 and 10), read again for the Nifty and Bank Nifty: each option's strike, type and open interest, and the near-month index future's close. The index's own close comes from round 5's Yahoo files.
- **Max pain:** for each option expiry date E of each index, on the trading day D files before E, the strike K among the listed strikes of E that minimises the sum over calls of open interest times max(K − strike, 0) plus the sum over puts of open interest times max(strike − K, 0).
- **The trade:** at that day's close, if max pain is above the index's close by more than a threshold, buy the near-month index future; if below by more than the threshold, sell it; else stay out. Close at E's close. Costs: round 5's index futures charges on both the opening and the closing trade.
- **The book:** each index is a sleeve with half the capital, and a month's return is the average of the two sleeves' summed trade returns (one sleeve alone in months the other has no expiry). Every expiry is used, weekly and monthly.
- **Grid:** D = 1 or 3 trading days before expiry, threshold 0 or 0.5% of the index. 4 grid points.

## Data check, fit and test

- **Data check, before the fit:** the share of expiries in the fit years where max pain could be found (at least 10 strikes with open interest on each side of the index) and both futures prices exist. It must be at least 90% for each index.
- **Fit:** expiries June 2016 to December 2020. A grid point qualifies with a Newey-West t of at least 2 and more than half its calendar years up. Among qualifiers, the highest fit Sharpe ratio is frozen in a commit.
- **Test:** expiries January 2021 to November 2026, run once, only if something is frozen. Checks reported with it: twice the costs, 2021 to 2023 and 2024 on separately, each index alone, and the share of trades that made money.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Reading the F&O files and the data check, committed.
4. Fit, and the frozen rule if any, committed.
5. Fit years before costs (description only).
6. Test once, committed as run, if anything was frozen.
7. Write-up.
