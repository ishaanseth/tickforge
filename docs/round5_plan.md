# Round 5 plan: Indian index futures

Written and committed before any Indian price was downloaded. The only data read so far is the first date Yahoo Finance lists for each series (Nifty 50 and Nifty Bank from 17 Sep 2007, Sensex from 1 Jul 1997, India VIX from 3 Mar 2008).

## The goal and the bar

The goal is a rule that makes money on Indian exchanges after realistic costs and is unlikely to be luck. Rounds 1 to 4 and the fund test made 19 tests of 18 ideas. Round 5 adds 14 ideas, so 33 tests in all, and a rule passes only if, on the unseen test years:

- its mean monthly return beyond the market is positive,
- it makes money in more than half the calendar years, and
- its one-sided Newey-West p-value (6 lags, monthly returns) is below **0.05 / 33 = 0.0015**.

Simple "try it and see" rules, like trading only at Monday's close, count toward the 33 exactly like the rules from papers.

## What is traded

Retail investors in India can only go short through futures, so every rule trades **index futures**: Nifty 50, and Nifty Bank for idea 28. The index is used as the futures price, and the gap between the two is modelled as a carry:

- A long futures position earns the index's price change minus a **carry of 5% a year** (the cash rate less the dividend yield), charged per calendar day held across a close. A short earns the opposite. Positions opened at the open and closed at the close pay no carry.
- The test also reports the result at a carry of 3% and of 7% a year. These are descriptions; the verdict uses 5%.

## Costs, at 2026 rates for every year

Per rupee of futures traded, as Zerodha's pricing page lists them in December 2026:

| Charge | Buy | Sell |
|---|---:|---:|
| Securities transaction tax (0.05% of sell value from 1 Apr 2026) | | 5.0 bps |
| Stamp duty (0.002% of buy value) | 0.2 bps | |
| NSE transaction charge (0.00183%) plus 18% GST | 0.22 bps | 0.22 bps |
| SEBI fee (Rs 10 per crore) plus 18% GST | 0.01 bps | 0.01 bps |
| Brokerage (Rs 20 an order on a Rs 10 lakh order) plus 18% GST | 0.24 bps | 0.24 bps |
| Slippage: half a spread and impact | 1.0 bps (Nifty), 1.5 bps (Bank Nifty) | 1.0 bps, 1.5 bps |

That is **1.66 bps a buy and 6.46 bps a sell** for Nifty (2.16 and 6.96 for Bank Nifty), so a round trip costs about 8 bps. Going short is a sell. STT was lower before April 2026, so using today's rates for every year is conservative. The test also reports results at twice these costs.

## Data

From Yahoo Finance's chart service, daily open, high, low and close, unadjusted (indices pay no splits):

- `^NSEI` Nifty 50 and `^NSEBANK` Nifty Bank, traded;
- `^BSESN` Sensex, for a pre-sample check (below) and for holidays;
- `^INDIAVIX` India VIX and `^GSPC` S&P 500, signals only.

Checks, fixed now:

- Nifty's trading days are the calendar. Other series are aligned to it.
- A close-to-close move of more than 20% in a day is treated as a data error and set to missing.
- An open counts only if it is present, positive, within 20% of the previous close and **not exactly equal to the previous close** (a stale open). Rules that trade at the open do nothing on a day without a valid open. If more than 20% of fit days lack a valid open, rules that trade at the open are dropped before the test.
- A holiday is a weekday between the first and last day that is missing from **both** Nifty and Sensex, so a gap in one feed is not taken for a holiday. Before Nifty's data starts in 2007 this rests on Sensex alone.
- Monthly F&O expiry is the last Thursday of the month up to August 2025 and the last Tuesday from September 2025, moved to the previous trading day when it falls on a holiday.
- An S&P 500 return is used on an Indian day only if its US date is earlier than the Indian date. The US market closes at 1:30 or 2:30 AM in India, before the 9:15 AM open.

## Fit, pre-sample check and test

- **Fit:** 17 Sep 2007 to 31 Dec 2016 (India VIX from 3 Mar 2008).
- **Test:** 1 Jan 2017 to 16 Dec 2026, used once. The prices were downloaded on 17 Dec 2026 before India's close, so that day's partial bar is dropped.
- **Pre-sample check:** where a rule can be run on the Sensex alone (with the S&P 500 for idea 30), it is also run on 1 Jul 1997 to 14 Sep 2007. It does not pick the rule, but a grid point qualifies only if its return beyond the Sensex there is also positive. This does not apply to ideas 22, 28 and 32, which need expiry dates, Nifty Bank or India VIX before they existed, nor to rules that trade at the open if fewer than 80% of Sensex's pre-sample days have a valid open.
- A grid point **qualifies** on the fit years if its Newey-West t-statistic is at least 2, it made money in more than half the fit years, and it passes the pre-sample check where that applies. Among qualifiers, the rule with the highest fit Sharpe ratio is frozen in a commit. An idea with no qualifier is not tested.
- **Every rule is judged on its return beyond the market:** its monthly return minus beta times Nifty futures' monthly excess return, with beta estimated on the fit years and frozen with the rule. Earning the market's own return is not counted as an edge.

## The ideas

Positions are in units of Nifty futures notional. Unless a rule says otherwise, it holds a fixed size of 1 and is held from one close to the next.

19. **Weekday** (Cross 1973; for India, Kumari and Mahendra 2006): hold the futures over one weekday only, from the previous trading day's close to that day's close. Grid: Monday to Friday, long or short (10 points). Buying at Monday's close and selling at Tuesday's close is the Tuesday point.
20. **Overnight or intraday** (Cliff, Cooper and Gulen 2008): hold every day from the close to the next open, or from the open to the close. Grid: overnight or intraday, long or short (4).
21. **Turn of the month** (Ariel 1987; Lakonishok and Smidt 1988): long over the last N trading days of a month and the first M of the next. Grid: N 1, 2, 3; M 1, 3 (6).
22. **Monthly expiry** (Stoll and Whaley 1987 on expiration days; studied on NSE by Vipul 2005): hold the last k trading days up to and including monthly expiry. Grid: k 1, 3, 5, long or short (6).
23. **Pre-holiday** (Ariel 1990): hold the last k trading days before a market holiday. Grid: k 1, 2, long or short (4).
24. **Halloween** (Bouman and Jacobsen 2002): long from November to April; from May to October flat or short. Grid: flat or short (2).
25. **Time-series momentum** (Moskowitz, Ooi and Pedersen 2012): at each Friday close, long or short by the sign of the past L trading days' return, sized to 10% volatility from the past 63 days and capped at 2. Grid: L 20, 60, 120, 250 (4).
26. **Moving average** (Brock, Lakonishok and LeBaron 1992): at each close, long if the close is above its n-day average, otherwise flat or short. Grid: n 50, 100, 200, flat or short (6).
27. **Buying after a big fall** (my own simple rule): after a day that falls by more than k times the past 63 days' standard deviation, long for the next h days. Grid: k 1.5, 2, 2.5; h 1, 5 (6).
28. **Bank Nifty against Nifty** (my own): at each Friday close, long Nifty Bank and short Nifty in equal notional by the sign of the spread's past L-day return (momentum) or against it (reversal), sized to 10% volatility from the spread's past 63 days and capped at 2. Grid: L 5, 20, 60; momentum or reversal (6).
29. **Volatility-managed Nifty** (Moreira and Muir 2017): at each Friday close, long with size 10% divided by the volatility of the past N days, capped at 2. Grid: N 21, 63 (2).
30. **Following the US** (Rapach, Strauss and Zhou 2013): hold the futures from the open to the close in the direction of the S&P 500's previous session, or against it, on all days or only when that move exceeded one standard deviation of its past 63 sessions. Grid: follow or fade, all or large (4).
31. **Opening gaps** (my own simple rule): when Nifty opens more than k% away from the previous close, hold from the open to the close in the gap's direction or against it. Grid: k 0.3%, 0.7%; follow or fade (4).
32. **High India VIX** (a fear premium, as in Bekaert and Hoerova 2014): when India VIX closes at or above the q quantile of its past 250 days, long for the next h days. Grid: q 0.8, 0.9; h 5, 20 (4).

## What gets reported

For each idea: the grid, the qualifiers and the frozen rule (fit file); the test once, with return, volatility, Sharpe, years up, worst fall and p-value. For each frozen rule, as description only: the test at twice the costs, at a carry of 3% and 7%, and in 2017 to 2021 and 2022 onwards.

## What this round cannot show

- **Index, not futures.** The futures basis moves around the assumed 5% carry, and a futures contract at the open does not trade exactly at the index's opening value.
- **No single stocks.** Yahoo has no prices for delisted Indian stocks, so any stock-picking test would favour survivors.
- **Fixed costs.** Slippage on Bank Nifty and at the open can be larger in fast markets.
