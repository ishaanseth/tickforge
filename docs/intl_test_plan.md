# Non-US test plan: rule 13 on 21 country markets

Written and committed before the rule was run on any non-US data. Before writing it, I downloaded the file below and looked only at its layout and at Japan's first rows (1975 and 1976); nothing was computed from it.

## Why this test

Round 3's rule 13, crash-aware residual industry momentum, earned 4.2% a year after costs on US industries from 2000 to October 2026 (one-sided p 0.026). That missed the round's bar of 0.05/13, so the US result alone cannot tell an edge from the best of thirteen tries. A market the rule has never seen is the cleanest second look.

## The data, and why it is countries, not industries

Kenneth French's library, the only data source this project can reach, publishes no industry portfolios outside the US. Its non-US files are regional factors, size and value or momentum sorts, and country market returns. Ranking momentum-sorted portfolios on momentum would only repeat the sort, so the closest honest test is to rank **country markets** instead of industries. Momentum across country indices is a known effect (Richards 1997; Asness, Moskowitz and Pedersen 2013), and like industries, countries are broad baskets that can be bought and shorted through index futures and funds.

- **File:** `F-F_International_Countries.zip`. One file per country, 21 countries: Australia, Austria, Belgium, Canada, Denmark, Finland, France, Germany, Hong Kong, Ireland, Italy, Japan, Malaysia, the Netherlands, New Zealand, Norway, Singapore, Spain, Sweden, Switzerland and the UK.
- **Series:** the first table in each file, "Value-Weight Dollar Returns, All 4 Data Items Not Reqd", column `Mkt`: the monthly value-weighted US-dollar return of each country's market, January 1975 (or the country's first month) to December 2025.
- **Market for the beta:** the equal-weighted average of the countries with a return that month. A value-weighted world market is not in the file, and the regional "Developed ex US" factors start only in 1990.
- **Every month is a test month.** The rule was fitted on US data only, so none of this data took part in choosing it.

## The rule, moved from daily to monthly data

The frozen US rule was L 12, K 10, V 63 days, with each industry's beta taken over the 252 days before formation. The country file is monthly, so three parts must change. These are fixed here, before the run:

| Part | US rule (daily) | Country test (monthly) |
|---|---|---|
| Formation | 12 months, ending one month before the decision | the same |
| Beta | 252 daily returns before formation end | 36 monthly returns before formation end (12 monthly points would be too noisy; 36 is the window Blitz, Huij and Martens 2011 use for residual momentum) |
| Score | 12-month return minus beta times the market's 12-month return | the same |
| Long and short | top and bottom 10 of 49 industries | top and bottom K countries, K = round(N × 10/49), at least 2, where N is the number of countries with a score that month |
| Holding | one month | the same |
| Volatility target | 10% a year from the past 63 days of the current weights, cap 2 times | 10% a year from the past 12 monthly returns of the current weights, cap 2 times (3 monthly points would be too noisy) |
| Costs | 10 bps per dollar traded, 0.25% a year borrow on shorts | the same, with the verdict also shown at double cost |

A country enters a month's ranking only if it has all 48 earlier monthly returns the score needs (36 for the beta and 12 for formation). The test starts in the first month with at least 8 eligible countries. Returns are in US dollars and are not hedged.

## The bar

This is one pre-registered test of one rule, so the bar is the usual one for a single test:

- the mean monthly return after costs is above 0,
- the rule makes money in more than half the calendar years,
- and the one-sided Newey-West p-value (6 lags) is below 0.05.

The write-up will also say whether it clears round 3's stricter 0.0038. If the rule passes here, the US near miss and this test together are the case for it. If it fails, rule 13 is dropped, and nothing about it is changed and run again.

## Changes after this commit

1. **Citation only.** The plan cited Richards (1997) for momentum across country indices; that paper is about long-horizon reversals. The right reference is Chan, Hameed and Tong (2000). Nothing in the test changed.
2. **What K came to.** Between 14 and 21 countries were eligible in each month, so K was 3 or 4, as the formula in the table gives.
