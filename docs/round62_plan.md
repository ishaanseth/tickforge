# Round 62 plan: four weak edges held together

Written and committed before any rule of this round was run on any years, and before any of its four parts was run on months from January 2021 on. Each idea so far has been judged alone, and the best of them earn a Sharpe ratio of about 0.6 to 0.8 after costs on their fit years: too little to pass a bar set by more than 120 tests. Edges that come from different sources and are held on different days should be close to unrelated, and the Sharpe ratio of an equal-risk mix of k unrelated streams grows like the square root of k. Funds that run many small strategies rely on this. Round 62 holds four of the strongest fits whose 2021 on months are still unseen, as one book.

**The parts were chosen after seeing their fit years**, so this counts as a new idea, and its own fit is not a fair test: it is reported, and it must clear the usual fit bar before the test runs, but only the test counts.

## The bar

Rounds 1 to 61 and the fund test made 125 tests. Round 62 adds 1 idea, so **126 tests**, and the book passes only if, on the test months, its mean monthly return is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 126 = 0.000397**. The return is judged **as it is**; the ETF part is already measured over cash.

## The four parts, each run by its own round's code with its setting fixed

- **A. Selling the dearest stock options (round 12, idea 69, K = 20):** at the close of the day after each monthly stock expiry, sell delta-hedged at-the-money straddles on the 20 stocks with the highest implied volatility, and close at the close of the day before the next expiry. Its raw net return per rupee of notional, with no market adjustment.
- **B. Away from max pain (round 59, D = 1, N = 20):** on the day before each monthly expiry, buy the 20 stock futures whose max pain is furthest below the future and sell the 20 furthest above, to the expiry's close.
- **C. The month's winners on the last day (round 61, the whole month, N = 20).**
- **D. Switching among Indian ETFs and gold (round 56, 6-month look-back, the top 1):** its daily return over 6.5% a year of cash, compounded by calendar month.

A, B and C are labelled by the month of the expiry that ends them; D by the calendar month. A runs from the day after one expiry to the day before the next, and B and C run on the last day, so A, B and C never hold positions on the same day.

## The book

- **Weights:** each part's weight is the inverse of the standard deviation of its monthly returns over the fit months, scaled so the four weights add up to 1. The weights are set by the fit and frozen with it.
- **A month's return:** the weighted sum of the parts' returns that month; a part with no return that month adds zero.

## Fit and test

- **Fit months:** July 2016 to December 2020. The book qualifies with a Newey-West t of at least 2 and more than half its calendar years up; then its weights are frozen in a commit. The fit report also gives each part's fit statistics and the correlations between parts.
- **Test months:** January 2021 to November 2026, run once, only if the book qualified. Checks reported with it: twice the costs in every part, 2021 to 2023 and 2024 on separately, each part alone, and the correlations between parts.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Fit, and the frozen weights if the book qualifies, committed.
4. Test once, committed as run, if it qualified.
5. Write-up.
