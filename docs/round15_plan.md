# Round 15 plan: three stock-futures signals from the shares' own past

Written and committed before any of these signals was computed. Round 15 reuses round 10's whole machine unchanged: its data, its monthly long-short book of NSE stock futures (buy the N highest scores and sell the N lowest at the close of the day after each monthly expiry, hold to the next expiry), its costs, its fit and its test. Only the scores are new. They use nothing but each share's daily return (round 8's share files, as round 10 already reads them) and the Nifty futures' daily excess return, up to and including the signal day.

## The bar

Rounds 1 to 14 and the fund test made 74 tests. Round 15 adds 3 ideas, so **77 tests**, and a rule passes only if, on the unseen test years (January 2021 to November 2026 expiries), its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 77 = 0.000649**.

## Three ideas, 8 grid points

75. **Betting against beta** (Frazzini and Pedersen 2014). Each stock's beta to the Nifty future over the last W days with a share return, needing at least 80% of them. Score: minus the beta, so the book buys low-beta futures and sells high-beta ones. Grid: W in {60, 120} × N in {10, 20} (4).
76. **Lottery stocks** (Bali, Cakici and Whitelaw 2011). Score: minus the largest daily share return in the last 21 days, needing at least 17 of them. The book buys the stocks with the smallest maximum and sells those with the largest. Grid: N in {10, 20} (2).
77. **Steady winners** (mine, after the "frog in the pan" idea of Da, Gurun and Warachka 2014 that gains made of many small up days last longer). Score: the share of up days less the share of down days over the last 120 days, needing at least 80% of them. Buy the steadiest risers, sell the steadiest fallers. Grid: N in {10, 20} (2).

W is at most 120 because the panel starts in May 2016 and a longer window would leave too many early fit periods without a score.

## Data check, before the fit

Round 11's check: at N = 10, an idea needs scores for at least 40 stocks in at least 90% of fit periods. An idea that fails is withdrawn by an amendment committed before the fit and still counts toward the 77.

## Fit, freeze and test

Round 10's rules exactly: fit on July 2016 to December 2020 expiries; a point qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of periods skipped; the best qualifying point by Sharpe ratio is frozen with its beta and run once on the test years, with round 10's checks (twice the costs and the two halves of the test). If nothing qualifies, nothing is tested.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed (with any amendment).
4. Fit and freeze, committed.
5. Test once, committed as run.
6. Write-up.
