# Round 19 plan: sell the shares nobody is trading, buy the ones everyone is

Written and committed before this rule was run on any year. **I chose this round after seeing round 18's fit years.** There, NSE shares whose trading had dried up over 20 days lost 13% to 17% a year beyond the market on 2009 to 2016 (t −2.7), while shares whose trading had jumped earned about nothing. Round 8's book could only buy, so it could not use that. This round uses round 10's book of stock futures, which can sell.

## What is and is not unseen

Round 10's fit years are July 2016 to December 2020 expiries; only July to December 2016 overlaps round 18's fit years. The test years, January 2021 to November 2026 expiries, have not been run for any volume score. The idea itself was suggested by round 18, so this round counts as a new test and says so.

## Machine

Round 10's, unchanged: at each monthly expiry, buy the N stock futures with the highest score and sell the N with the lowest, held to the next expiry; round 10's costs; a period with fewer than 4N scored stocks is skipped; fit on July 2016 to December 2020, frozen on the best qualifying Sharpe, tested once on January 2021 to November 2026.

## Idea 83, 2 grid points

The share's average rupees traded on NSE's cash market over the 20 days ending on the signal day, divided by its average over the 120 days before them, less 1, exactly as round 18 measured it. Both windows need a share price on at least 80% of their days. Shares are matched to futures by the symbol each carries in that day's share file, as round 10 matched share returns. N = 10 or 20. No other setting is tried.

## The bar

Rounds 1 to 18 and the fund test made 82 tests. Round 19 adds 1, so **83 tests**, and a frozen rule passes only if, on the test years, its mean monthly return beyond the market is positive, more than half its years are up, and its one-sided Newey-West p (6 lags) is below **0.05 / 83 = 0.000602**. A setting qualifies on the fit with a Newey-West t of at least 2, more than half its years up and at most 10% of periods skipped.

## Data check (before the fit)

At N = 20, at least 80 scored stocks in at least 90% of fit periods. If not, the round stops and is still counted.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit and freeze, committed.
5. Test once, committed as run.
6. Write-up.
