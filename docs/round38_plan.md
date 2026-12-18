# Round 38 plan: long-term losers

Written and committed before this rule was run.

## Why this round

De Bondt and Thaler (1985) found that US shares with the worst returns over the previous three to five years beat the best ones over the following years, as investors overreact to a long run of bad news and the price later corrects. Fama and French (1996) count it among the patterns their three factors explain, which in India, where value data is hard to get for free, makes a price-only stand-in worth testing. Sehgal and Balakrishnan (2002) report long-horizon reversal in Indian shares in the 1990s. Rounds 8 and 17 used one month (idea 51) and the last 6 or 12 months (idea 48) of a share's price, and round 17 its same calendar month, but nothing used its return two to three years back. A long-term rule trades rarely, so costs stay low.

## Machine

Round 8's, unchanged, through round 17's monthly returns: at each month end, the 200 most traded NSE company shares with 230 of the last 250 days priced; buy the N with the highest score in equal weights, held against a short in Nifty of the same value; round 8's costs; fit on 2009 to 2016, frozen on the best qualifying Sharpe, tested once from January 2017. A score uses only month ends up to the signal month end. If fewer than 2N eligible stocks have a score at a month end, the book does not trade that month, as in round 17.

## Idea (102), 2 grid points

- **102. Long-term losers.** The score is minus the share's return over the 24 months that end 12 months before the signal month end (months t−35 to t−12, so the last 12 months, where momentum works the other way, are skipped). A share needs a valid month (a close on 80% of its trading days, as in round 17) in at least 20 of those 24. It buys the N shares that fell the most, or rose the least. N = 20 or 40.

The share files start in October 2007, so the first score is at the month end three years later, and the fit runs from late 2010 to 2016.

## The bar

Rounds 1 to 37 and the fund test made 101 tests. Round 38 adds 1, so **102 tests**, and a frozen rule passes only if, from 2017 to 16 December 2026, its mean monthly return beyond the market is positive, more than half its years are up, and its one-sided Newey-West p (6 lags) is below **0.05 / 102 = 0.000490**. A setting qualifies on the fit with a Newey-West t of at least 2 and more than half its years up.

## Data check (before the fit)

Month ends must be consecutive calendar months. With N = 40 the score needs at least 80 scored eligible stocks in at least 90% of month ends from December 2010 to November 2016. If not, it is reported and the idea is dropped before the fit, still counted.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit and freeze, committed.
5. Fit years before costs (description only).
6. Test once, if anything is frozen.
7. Write-up.

## References

- De Bondt, W. F. M. and Thaler, R. (1985). Does the stock market overreact? *Journal of Finance* 40(3), 793-805.
- Fama, E. F. and French, K. R. (1996). Multifactor explanations of asset pricing anomalies. *Journal of Finance* 51(1), 55-84.
- Sehgal, S. and Balakrishnan, I. (2002). Contrarian and momentum strategies in the Indian capital market. *Vikalpa* 27(1), 13-19.
