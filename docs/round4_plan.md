# Round 4 plan: four new ideas on Europe, Japan and Asia Pacific

Written and committed before any round 4 data was downloaded.

## Why this data

Fourteen tests have not found a rule that makes money reliably. Round 3 used US data, and its best rule then failed on 21 non-US country markets. The main data this project can reach that no round has used is Kenneth French's daily regional factors: the market, size (SMB), value (HML), profitability (RMW), investment (CMA) and momentum (WML) for Europe, Japan and Asia Pacific ex Japan, from about July 1990. North America's factors are read too, but only as a signal for idea 18; nothing is traded there.

Files (all `_CSV.zip`, daily):

- `Europe_5_Factors_Daily`, `Japan_5_Factors_Daily`, `Asia_Pacific_ex_Japan_5_Factors_Daily`, `North_America_5_Factors_Daily`
- `Europe_Mom_Factor_Daily`, `Japan_Mom_Factor_Daily`, `Asia_Pacific_ex_Japan_MOM_Factor_Daily`, `North_America_Mom_Factor_Daily`

Returns are in US dollars. Only days present in all eight files are used.

## Fit and test

- **Fit:** the first common day (about July 1990) to 31 Dec 2006, about 16 years.
- **Test:** 1 Jan 2007 to the last day in the files, used once after the chosen rules are committed in `results/round4/frozen.json`. That is about 19 years, including 2008, 2020 and 2022.
- Each idea trades all three regions at once, with equal weight, so every test month pools three markets.
- As in round 3, the test days are on disk during fitting; the fit code scores only days up to 31 Dec 2006.

## The ideas (numbered 15 to 18)

Every rule rebalances at month end unless stated, chooses weights from data up to that day's close and holds them from the next day.

15. **Time-series momentum on regional markets** (Moskowitz, Ooi and Pedersen 2012). For each region, go long the market if its excess return over the past L months (3, 6, 12) is positive and short if negative, sized to 10% volatility a year from its past N days (21, 63), capped at 2 times. 6 points. Judged as its return over its fit-year beta to the equal-weighted regional market, like round 3's idea 12, because it is long more often than short.
16. **Factor momentum** (Gupta and Kelly 2019; Ehsani and Linnainmaa 2022). For each of the 15 factors (5 factors in 3 regions), hold +1/15 if its return over the past L months (1, 6, 12) is positive and either −1/15 or nothing if it is negative (mode: long-short or long-only). The whole book is sized to 10% volatility a year from its past 63 days, capped at 2 times. 6 points.
17. **State-gated momentum** (Cooper, Gutierrez and Hameed 2004; Barroso and Santa-Clara 2015). Momentum crashes come after bear markets. For each region, hold its momentum factor only when the region's market has risen over the past G months (12, 24, 36), sized to 10% volatility a year from the factor's past N days (63, 126), capped at 2 times. 6 points.
18. **US-led factor timing (my own).** News reaches US prices first, and Rapach, Strauss and Zhou (2013) find that lagged US market returns predict other markets. If factor returns share that lag, the sign of a North American factor's recent return should predict the same factor abroad. For each of the 15 factors, hold +1/15 or −1/15 by the sign of the North American version of that factor over the past L days (5, 21, 63), rebalancing every R trading days (5, 21). 6 points. Because each region's close comes before the US close on the same date, the signal uses North American returns only up to the day before the decision day, so no position uses a US return that came after the region's own close.

24 grid points in all. Ideas 15 and 17 use each region's own data only.

## Costs

- **Regional markets (idea 15)**, through index futures: 2 bps of each dollar traded.
- **Factors (ideas 16 to 18).** The factors are long-short portfolios of stocks. Each unit held is charged a monthly cost for the factor's own rebalancing: 0.15% a month for SMB, HML, RMW and CMA, which are re-formed once a year, and 0.5% a month for momentum, as in round 3. Each change in a factor's weight costs 10 bps per unit. These are assumptions, not estimates, and costs outside the US are likely higher; the write-up will show ideas 16 to 18 at half and double the holding cost.
- Charged on fit and test days alike.

## How a rule is chosen

Exactly as in round 3. Daily net returns are compounded to months. A grid point qualifies on the fit years if the Newey-West t-statistic (6 lags) of its mean monthly return is at least 2 and it makes money in more than half the fit years. The qualifying point with the highest Sharpe ratio is frozen. An idea with no qualifying point is not tested.

## The bar on the test years

18 ideas have now been tried, so a frozen rule passes only if all three hold on the test years:

- mean monthly return after costs above 0,
- money made in more than half the calendar years,
- one-sided Newey-West p-value below 0.05 / 18 = 0.0028.

## What this cannot hide

- Ideas 15 and 16 come from papers whose authors saw data that overlaps these test years: time-series momentum's sample ends in 2009, and the factor momentum papers appeared from 2019. Their results will be shown again from 2010 and from 2019, as a check that does not change the verdict. Idea 17's paper ends in 1995, before the test.
- French's regional factors are built from large and small stocks alike, so the trading costs above may be too low for small caps in Asia Pacific.

## Changes after this commit

1. **Data range.** Downloaded 17 Dec 2026. The daily momentum files start on 1 Nov 1990, so the common days run from 1 Nov 1990 to 30 Oct 2026; the fit years start there rather than in July. Nothing else changed.
