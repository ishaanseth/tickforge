# Round 3 plan: thousands of unseen days instead of thirteen

Written and committed before any round 3 data was downloaded.

## Why change the data

Round 2's best rule, the closing auction trade, made $2,041 on 13 test days, but its daily results were so noisy that about 140 test days would be needed to tell an edge from luck. Nasdaq's public server has only three more full ITCH days (2019-05-30, misfiled in the PSX folder; 2025-11-28, a half day; and an imbalance-only file for 2022-05-09), so the auction idea cannot be settled there.

Round 3 therefore moves to daily returns, where a long unseen period exists. Kenneth French's data library publishes daily returns from July 1926 for the market, the risk-free rate, the momentum factor and 49 value-weighted industry portfolios built from all CRSP stocks, delisted firms included, so the data has no survivorship bias.

## Fit and test

- **Fit:** 1 Jul 1926 to 31 Dec 1999. Every grid point is run on these days only, and the rule for each idea is chosen from them.
- **Test:** 1 Jan 2000 to the last day in the files, used once, after the chosen rules are committed in `results/round3/frozen.json`. That is about 26 years and 6,700 trading days.
- The test files cover the whole history, so the test days are on disk during fitting. The fit code reads only returns up to 31 Dec 1999 for scoring, and nothing from 2000 on is summarised or plotted before the freeze.
- **What this cannot hide:** the ideas come from published papers, and some of those papers studied years that overlap the test (Barroso and Santa-Clara to 2011, Moreira and Muir to 2015). Their authors also knew how the 1990s went. So results for those ideas are reported a second time for the years after each paper's sample ended, as a check that does not change the verdict.

## The ideas (numbered 9 to 13, after the eight in rounds 1 and 2)

9. **Industry momentum** (Moskowitz and Grinblatt 1999). Rank the 49 industries by their return over the past L months (3, 6, 12), skipping S months (0, 1), buy the top K and short the bottom K (5, 10), and hold H months (1, 3, 6). 36 grid points.
10. **Industry short-term reversal.** Rank by the last F days (5, 21), buy the K losers and short the K winners (5, 10), rebalance every R days (5, 21). 8 points.
11. **Risk-managed momentum** (Barroso and Santa-Clara 2015). Hold the Fama-French momentum factor scaled to a target volatility (10%, 12%, 15% a year) using its realised volatility over the past N days (21, 63, 126), capped at 2 times, rebalanced monthly. 9 points.
12. **Volatility-managed market** (Moreira and Muir 2017). Hold the market excess return scaled by 1 over its realised variance or volatility over the past N days (21, 63), capped at 1.5 or 2 times, rebalanced monthly. The scaling constant is set so the average weight is 1 over the fit years, so it is known before the test. 8 points.
13. **Crash-aware residual industry momentum (my own).** Industry momentum crashes when the market rebounds after a fall, because after a fall the losers are high-beta industries (Daniel and Moskowitz 2016). This idea ranks industries on the part of their past L-month return (6, 12, skipping a month) that the market does not explain, using each industry's beta over the year before, buys the top K and shorts the bottom K (5, 10), and sizes the whole book to 10% volatility a year from its own past V days (63, 126), capped at 2 times. 8 points.

69 grid points in all.

## Costs

Charged on the fit and test days alike, on every change of weight:

- Industry portfolios, as baskets of large stocks or sector funds: 10 bps of each dollar traded, and a 0.25% a year borrow fee on the short side.
- The market, through index futures: 2 bps of each dollar traded. Futures returns are excess returns, so leverage is financed at the risk-free rate.
- The momentum factor is a long-short portfolio of single stocks that turns over heavily every month. Its trading cost is assumed to be 0.5% a month per unit held, plus 10 bps on each change in the scaling. This is an assumption, not an estimate from this data; Novy-Marx and Velikov (2016) show that such costs are large for momentum, and the write-up will show how the verdict moves at half and double this cost.

Costs in the 1920s to 1960s were much higher than these. That makes the fit years flatter than they really were, which can only make an idea look better on the fit years, not on the test.

## How a rule is chosen

- Daily net returns are compounded to months. A grid point qualifies on the fit years if the Newey-West t-statistic (6 lags) of its mean monthly return is at least 2 and it makes money in more than half the fit years. The qualifying point with the highest Sharpe ratio is frozen. An idea with no qualifying point is not tested.
- Idea 12 holds the market, so it is judged on what it adds to the market: its monthly return minus beta times the market's, with beta estimated on the fit years and frozen with the rule. That is a portfolio one could actually hold.

## The bar

A frozen rule **makes money** only if, on the test years:

- its mean monthly net return (for idea 12, net of the frozen beta times the market) is positive,
- it makes money in more than half the calendar years, and
- the one-sided p-value of the Newey-West t-statistic is below 0.05 / 13 = 0.0038, because 13 ideas have now been tried across the three rounds.

Data are fetched by `make data-french`; `make round3` fits, writes `frozen.json` with [`freeze.py`](../scripts/round3/freeze.py), and after the freeze commit runs the test and [`r3report.py`](../scripts/round3/r3report.py).

## Changes after this commit

Any change is listed here with its reason and says whether it was made before or after the test.

1. **Before the freeze:** the files were downloaded on 17 Dec 2026 and end on 30 Oct 2026. The three files share days only from 3 Nov 1926, when the momentum series starts, so the fit years run from 3 Nov 1926, not 1 Jul. Their md5s are in `results/round3/source_md5.json` and in each `*_fit.json`.
