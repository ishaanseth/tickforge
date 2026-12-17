# Round 6 plan: Indian sectors and midcaps, hedged with Nifty futures

Written and committed before any round 6 price was downloaded. The only round 6 data read so far is the name and first date Yahoo Finance lists for each series below. The Nifty 50 prices are the ones round 5 already downloaded (data ending 16 Dec 2026).

## Why this round

Round 5 traded the Nifty itself, and timing one index after costs found nothing. Round 6 asks a different question: **which part of the Indian market to hold**, with the market's own move hedged away. That is where most published equity anomalies live (momentum across industries, low volatility, size), and the hedge means a rule cannot pass by simply riding the Nifty.

## The goal and the bar

Rounds 1 to 5 made 33 tests. Round 6 adds 8 ideas, so **41 tests**, and a rule passes only if, on the unseen test years:

- its mean monthly return beyond the market is positive,
- it makes money in more than half the calendar years, and
- its one-sided Newey-West p-value (6 lags, monthly returns) is below **0.05 / 41 = 0.00122**.

## What is traded

Each rule holds a basket that tracks a sector or size index on the cash market (delivery), and shorts Nifty futures for the same rupee amount, so the hedged daily return is the basket's return minus the Nifty's. Both are price indices. Funding the basket costs the cash rate, and the short future earns the cash rate less the Nifty's dividend yield, so the only thing left out is the gap between the basket's and the Nifty's dividend yields, taken as zero. When a rule is out of the market it holds nothing.

Every rule is then judged, as in round 5, on its monthly return minus a beta (estimated on the fit years and frozen with the rule) times Nifty futures' monthly excess return.

## Costs, at 2026 rates for every year

Cash delivery, per rupee traded (Zerodha's equity delivery charges, December 2026):

| Charge | Buy | Sell |
|---|---:|---:|
| Securities transaction tax (0.1% each side) | 10.0 bps | 10.0 bps |
| Stamp duty (0.015% of buy value) | 1.5 bps | |
| NSE transaction charge (0.00297%) plus 18% GST | 0.35 bps | 0.35 bps |
| SEBI fee (Rs 10 per crore) plus 18% GST | 0.01 bps | 0.01 bps |
| Brokerage | 0 | 0 |
| Slippage: half a spread and impact | 5 bps (sectors, Nifty Next 50), 10 bps (Nifty Midcap 50) | same |

That is about **17 bps a buy and 15 bps a sell** for a sector basket, so switching one sector for another costs about 32 bps. The Nifty futures hedge pays round 5's futures charges (1.66 bps a buy, 6.46 bps a sell) whenever its size changes, and **rolls every month at expiry**, paying a sell and a buy on the whole hedge (about 8 bps a month). The test also reports results at twice all these costs.

## Data

From Yahoo Finance's chart service, daily closes:

- Ten NSE sector indices: Nifty IT (`^CNXIT`), Bank (`^NSEBANK`), Auto (`^CNXAUTO`), FMCG (`^CNXFMCG`), Pharma (`^CNXPHARMA`), Metal (`^CNXMETAL`), Realty (`^CNXREALTY`), Energy (`^CNXENERGY`), PSU Bank (`^CNXPSUBANK`) and Media (`^CNXMEDIA`). Yahoo lists IT and Bank from 17 Sep 2007 and the other eight from between Jul 2010 and 4 Aug 2011.
- Nifty Midcap 50 (`^NSEMDCP50`, from 24 Sep 2007) and Nifty Next 50 (`^NSMIDCP`, from 17 Sep 2007).
- US dollar to rupee (`INR=X`), a signal only.
- Nifty 50 from round 5's download, for the hedge, the calendar and the market return.

Checks, fixed now:

- Nifty's trading days are the calendar. A series' close is used only on days it has one; a missing close is carried forward for at most 5 trading days, after which the series has no return until it reappears.
- A close-to-close move of more than 20% is treated as a data error; that day's return is set to zero for every holding and the day is counted in the results.
- A sector can be chosen only if it has a close on the signal day and on the day its lookback starts.
- The dollar-rupee rate is used on an Indian day only from a date strictly earlier than that day.
- The data are cut at 16 Dec 2026, the last full day in round 5's download.

## Timing

Every signal uses closes up to day t. The trade is made at the close of day t + 1 and the new holding earns from day t + 2. NSE's close is an average of the last 30 minutes of trading, so trading at the same close that made the signal would quietly look ahead; the one-day wait removes that.

## Fit, pre-sample check and test

- **Fit:** 5 Aug 2011 (the first day all ten sectors have prices) to 31 Dec 2018.
- **Test:** 1 Jan 2019 to 16 Dec 2026, used once.
- Lookbacks may reach back before 5 Aug 2011 where the data exist, but no return before that date counts toward the fit. A rule's results start on its first day with a full signal.
- **Pre-sample check** for ideas 39 and 40, which need only Nifty, Nifty IT, Midcap 50, Next 50 and the rupee: they are also run on 24 Sep 2007 to 4 Aug 2011, and a grid point qualifies only if its return beyond the market there is also positive.
- A grid point **qualifies** if its Newey-West t-statistic on the fit years is at least 2 and it made money in more than half the fit years (and passes the pre-sample check where that applies). Among qualifiers, the one with the highest fit Sharpe ratio is frozen in a commit. An idea with no qualifier is not tested.
- The test reports the frozen rule's result, and as descriptions only: twice the costs, 2019 to 2022 and 2023 onwards.

## The eight ideas

Ideas 34 to 38 choose among the ten sectors, hold the chosen ones in equal amounts and rebalance at each month end (idea 35 at each week end).

34. **Sector momentum** (Moskowitz and Grinblatt 1999): hold the k sectors with the highest return over the past L months. Grid: L 3, 6, 12; k 2, 3 (6 points).
35. **Sector reversal, weekly** (a "try it" rule; Lehmann 1990 for single stocks): at each week end hold the k sectors with the lowest return over the past n trading days. Grid: n 5, 21; k 2, 3 (4).
36. **Low-volatility sectors** (Baker, Bradley and Wurgler 2011): hold the k sectors with the lowest daily volatility over the past n days. Grid: n 60, 250; k 2, 3 (4).
37. **Same-month seasonality** (Heston and Sadka 2008): hold the k sectors with the highest average return in the coming calendar month across all earlier years, once at least three earlier years exist. Grid: k 2, 3 (2).
38. **Near the 52-week high** (George and Hwang 2004): hold the k sectors whose close is nearest their highest close of the past 250 days. Grid: k 2, 3 (2).
39. **Midcaps** (Banz 1981): hold Nifty Midcap 50 or Nifty Next 50 against the Nifty, either always or only when its return beyond the Nifty over the past L months is positive, checked at each month end. Grid: index Midcap 50 or Next 50; always, L 6, L 12 (6).
40. **Weak rupee, long IT** (my own rule: IT companies earn in dollars): at each week end, hold Nifty IT against the Nifty when the dollar-rupee rate rose over the past n days, otherwise hold nothing. Grid: n 5, 20, 60 (3).
41. **State banks against private banks** (my own "try it" rule): at each week end, hold Nifty PSU Bank or Nifty Bank, whichever had the higher (momentum) or lower (reversal) return over the past n days. Grid: n 20, 60; momentum or reversal (4).

## What this round cannot show

- **Indices, not baskets.** A real basket or sector ETF tracks its index with some error, and most sector ETFs started trading only after 2019.
- **Price indices.** Dividend yields differ across sectors (FMCG and PSU banks against IT), and the hedge assumes they do not.
- **Short history.** Eight sectors start in 2010 or 2011, so the fit has about 7 years and the test 8.

## Amendment before the fit (17 Dec 2026)

Yahoo Finance returned no daily history for Nifty Media (`^CNXMEDIA`): one monthly bar, whichever way the dates were asked for. The sector ideas therefore choose among **nine** sectors, without Media. Nothing else changes: the fit still starts on 5 Aug 2011, and no grid, cost or date was revisited. This was decided after counting the bars in each file and before any return was computed.
