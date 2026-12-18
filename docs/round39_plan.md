# Round 39 plan: long-term winners

Written and committed before this rule was run, but **after** round 38's fit was seen, which is why this idea was chosen.

## Why this round

Round 38 bought the shares with the worst returns over months t−35 to t−12 and they lost 22.3% a year beyond the market from late 2010 to 2016, down in every one of the 7 years (t −2.11). The opposite rule, buying the shares with the best returns over the same window, was not part of round 38 and is a new idea. It is chosen because of what round 38's fit showed, so its fit years are not a fair check: a rule picked after seeing 2010 to 2016 will tend to look good there. **The test years, 2017 to 16 December 2026, have not been looked at by round 38 or by this rule, and they decide.** The fit is still run as in every round, and the rule is tested only if a setting qualifies.

The rule buys shares that rose most over two to three years, which is long-horizon momentum. Round 8's momentum (idea 48) used the last 6 or 12 months and nothing qualified on 2009 to 2016.

## Machine

Round 38's, unchanged: round 8's machine through round 17's monthly returns, the 200 most traded NSE company shares each month end, buy the N with the highest score in equal weights against a short in Nifty of the same value, round 8's costs, fit on 2009 to 2016 (in practice November 2010 on, the first month end with three years of share files behind it), frozen on the best qualifying Sharpe, tested once from January 2017. A month end with fewer than 2N scored eligible shares is not traded.

## Idea (103), 2 grid points

- **103. Long-term winners.** The score is the share's return over months t−35 to t−12 (round 38's score with its sign flipped), with at least 20 of those 24 months valid. Buy the N with the highest score. N = 20 or 40.

## The bar

Rounds 1 to 38 and the fund test made 102 tests. Round 39 adds 1, so **103 tests**, and a frozen rule passes only if, from 2017 to 16 December 2026, its mean monthly return beyond the market is positive, more than half its years are up, and its one-sided Newey-West p (6 lags) is below **0.05 / 103 = 0.000485**. A setting qualifies on the fit with a Newey-West t of at least 2 and more than half its years up.

## Data check

The score is round 38's with the sign flipped, so it is defined on exactly the same shares and month ends, and round 38's data check (passed) applies unchanged. It is rerun and saved for this round.

## Checks on a tested rule

None can turn a fail into a pass: twice the costs, 2017 to 2021 and 2022 on separately.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit and freeze, committed.
5. Fit years before costs (description only).
6. Test once, if anything is frozen, committed as run.
7. Write-up.

## References

- De Bondt, W. F. M. and Thaler, R. (1985). Does the stock market overreact? *Journal of Finance* 40(3), 793-805.
- Jegadeesh, N. and Titman, S. (1993). Returns to buying winners and selling losers: implications for stock market efficiency. *Journal of Finance* 48(1), 65-91.
