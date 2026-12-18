# Round 46 plan: residual momentum

Written and committed before this rule was run.

## Why this round

Round 8's plain momentum (idea 48) did not qualify in India. Plain momentum buys shares that rose with the market as much as shares that rose on their own news, so it loads on beta and crashes when the market turns. Gutierrez and Prinsky (2007) and Blitz, Huij and Martens (2011) rank shares instead on the part of their return the market does not explain, scaled by how noisy that part was. In the US and in most other markets, including emerging ones (Blitz, Hanauer and Vidojevic 2020), this residual momentum earned about as much as plain momentum with half the risk and no crashes. It trades monthly, so costs stay low. No earlier round ranked Indian shares on returns with the market taken out.

## Machine

Round 8's, unchanged: at each month end, the 200 most traded NSE company shares with 230 of the last 250 days priced; buy the N with the highest score in equal weights, held against a short in Nifty of the same value; round 8's costs; fit on 2009 to 2016, frozen on the best qualifying Sharpe, tested once from January 2017. A score uses only days up to the signal month end. If fewer than 2N eligible stocks have a score at a month end, the book does not trade that month, as in rounds 17 and 38.

## Idea (110), 2 grid points

- **110. Residual momentum.** The formation window is the trading days after the month end 12 months back, up to and including the month end 1 month back (months t−11 to t−1, so the latest month, where short-term reversal works, is skipped). Over those days each share's daily return is regressed on Nifty's daily close-to-close return with an intercept, by least squares. The score is the intercept divided by the standard deviation of the regression's residuals: the share's daily return beyond what its beta to Nifty explains, per unit of its own noise. A share needs a return on at least 90% of the window's trading days. N = 20 or 40.

The same-window regression is used because the share files start in October 2007, and a separate 36-month estimation window, as in Blitz, Huij and Martens, would leave the fit only from late 2011. This is a stated difference from their rule.

## The bar

Rounds 1 to 45 and the fund test made 109 tests. Round 46 adds 1, so **110 tests**, and a frozen rule passes only if, from 2017 to 16 December 2026, its mean monthly return beyond the market is positive, more than half its years are up, and its one-sided Newey-West p (6 lags) is below **0.05 / 110 = 0.000455**. A setting qualifies on the fit with a Newey-West t of at least 2 and more than half its years up.

## Data check (before the fit)

Month ends must be consecutive calendar months. With N = 40 the score needs at least 80 scored eligible stocks in at least 90% of month ends from January 2009 to November 2016. If not, it is reported and the idea is dropped before the fit, still counted.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit and freeze, committed.
5. Fit years before costs (description only).
6. Test once, if anything is frozen.
7. Write-up.

## References

- Blitz, D., Hanauer, M. X. and Vidojevic, M. (2020). The idiosyncratic momentum anomaly. *International Review of Economics and Finance* 69, 932-957.
- Blitz, D., Huij, J. and Martens, M. (2011). Residual momentum. *Journal of Empirical Finance* 18(3), 506-521.
- Gutierrez, R. C. and Prinsky, C. A. (2007). Momentum, reversal, and the trading behaviors of institutions. *Journal of Financial Markets* 10(1), 48-75.
