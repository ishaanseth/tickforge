# Round 48 plan: pairs trading in stock futures

Written and committed before any pair was formed or traded.

## Why this round

Every earlier round ranked shares once a month or traded an index. Pairs trading is a different kind of rule: it finds two shares whose prices have moved together, and when they drift apart it buys the one that fell behind and sells the one that ran ahead, betting that they come back together. Gatev, Goetzmann and Rouwenhorst (2006) found that this earned about 11% a year in US shares from 1962 to 2002, well beyond what reversal alone explains, though less in later years (Do and Faff 2010). It trades many times a year across many pairs, so a real edge would show up with more certainty than a monthly rule can. In India a share can be sold short for more than a day only through its future, so the rule trades stock futures.

## The bar

Rounds 1 to 47 and the fund test made 111 tests. Round 48 adds 1 idea, so **112 tests**, and a frozen rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 112 = 0.000446**.

## Data

- Round 8's share panel (split-adjusted daily returns and closes, 2007 to 16 December 2026) for prices, matched to the stocks with futures through each day's NSE share file, as in round 47.
- Round 10's daily stock futures files (May 2016 to 16 December 2026) for which shares have a future on each day.
- **Prices are the shares', costs are the futures'.** The book's daily return on each leg is the share's daily return, not its future's. A future's gap to its share moves a little from day to day, so this adds a little noise, and the plan says so before any result is seen. Costs are round 10's stock futures costs.

## The idea (112), and its grid

GGR's distance method, unchanged except where said:

- **Formation.** At each month end from May 2016, take the shares with a future that day and a close on at least 95% of the last 250 trading days. Build each one's total return index over those 250 days, scaled to 1 on the first day. Every pair's distance is the sum of squared differences between the two scaled indices. The n pairs with the smallest distance are kept; as in GGR, a share may appear in more than one pair. The spread's standard deviation over the formation window is kept for each pair.
- **Trading.** For the next 126 trading days, each pair's indices are rescaled to 1 at the start of trading. When the gap between them closes a day more than 2 formation standard deviations apart, the pair is opened at the next day's close: buy the lower, sell the higher, equal rupees. It is closed at the next day's close after the day the indices cross, at the end of the 126 days, or at the close of the last day either share has a future. A closed pair may open again.
- **Capital.** A new portfolio starts each month and trades for 6 months, so 6 run at once, each given one sixth of capital, each pair one n-th of that, with each leg the size of the pair's capital. Capital not in a pair earns nothing beyond the market.
- **Costs.** Round 10's cost per rupee for buying and selling a stock future, charged on both legs at opening and closing, and on both legs again at each monthly expiry while a pair is open (the roll).
- **Grid:** n = 10 or 20 pairs. 2 grid points.

## Fit and test

- **Fit:** monthly returns from November 2016 (the first month with all six portfolios trading) to December 2020, beyond Nifty as in round 8, with a Newey-West t of at least 2 and more than half the years up. The qualifying point with the highest Sharpe ratio is frozen with its beta.
- **Test:** January 2021 to 16 December 2026, run once, only if a point is frozen. Checks (none can turn a fail into a pass): twice the costs, 2021 to 2023 and 2024 on.

## Data check, before the fit

For the formation month ends from May 2016 to June 2020: at least 90% must have 100 or more shares with a future and a full formation window; and the n = 20 grid point must open at least 100 pair trades in the fit months. If not, it is reported and the idea is dropped before the fit, still counted.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit, and the frozen rule if any, committed.
5. Fit years before costs (description only).
6. Test once, committed as run, if anything was frozen.
7. Write-up.

## References

- Do, B. and Faff, R. (2010). Does simple pairs trading still work? *Financial Analysts Journal* 66(4), 83-95.
- Gatev, E., Goetzmann, W. N. and Rouwenhorst, K. G. (2006). Pairs trading: performance of a relative-value arbitrage rule. *Review of Financial Studies* 19(3), 797-827.
