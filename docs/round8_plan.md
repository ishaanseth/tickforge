# Round 8 plan: picking Indian stocks

Written on 17 December 2026, before any stock price was downloaded. Every number below is fixed before the fit, and the test is run once.

## The goal and the bar

Rounds 1 to 7 tested 47 ideas and none passed. Round 5 left out single stocks because Yahoo has no prices for delisted Indian stocks. NSE's own daily share price files (the capital market bhavcopy) list every stock that traded that day, including those later delisted, so round 8 can pick stocks without favouring survivors.

Round 8 adds 6 ideas, so 53 have been tested in all. A rule passes only if, on the test years, its mean monthly return beyond the market is positive, more than half of its calendar years are up, and its one-sided Newey-West p (6 lags) is below 0.05 / 53 = 0.00094.

## What is traded

- **Long a basket of stocks, short Nifty futures of the same value.** India does not allow overnight short sales of shares outside the futures market, so every rule is long-only in stocks, with the market taken out by a Nifty futures short.
- **Equal weights at each rebalance, left to drift until the next one.** Costs are charged on the trades from the drifted weights back to the new target.
- **Timing:** each signal uses prices up to the last trading day of a month (day t). The basket is bought at the close of day t + 1 and earns from t + 2, as in round 6.

## The stocks a rule may pick

At each month end, a stock is eligible if:

- it traded in the EQ series that day;
- it has a closing price on at least 230 of the last 250 trading days;
- it is among the 200 stocks with the largest median daily traded value over the last 120 trading days.

Stocks are followed by ISIN, so a change of ticker does not break a price history.

## Prices and returns

- **Daily return:** close divided by the file's previous close, less 1. NSE sets the previous close to the adjusted base price on the day a stock goes ex for a split, bonus or rights issue, so this return already allows for them. Before the fit I check this on the files only (no rule is run): the share of daily moves beyond 40% must be under 0.01% of stock days. Dividends are not added back, which understates every long basket slightly.
- **Missing prices:** a held stock with no price is held at its last price for up to 5 trading days. If it has no price after that and does not return, it is sold at its last price less 30% (Shumway 1997 for delisting losses), then dropped.
- **Daily moves beyond 40%** are treated as data errors and set to zero.
- **Market return:** Nifty futures, built from round 5's Nifty data with 5% a year of carry.

## Costs, at 2026 rates for every year

- **Shares (delivery):** STT 0.1% on each buy and sell; stamp duty 0.015% on buys; NSE transaction charge 0.00297%; SEBI Rs 10 a crore; GST of 18% on the exchange and SEBI charges; slippage of 0.10% each way.
- **Nifty futures hedge:** round 5's futures costs, with a monthly roll at expiry.
- **Check:** every rule is also run at twice these costs.

## Fit and test

- **Fit:** holdings from January 2009 to December 2016. A grid point qualifies if its return beyond the market has a Newey-West t of at least 2 and more than half of its fit years are up. The qualifying point with the highest Sharpe ratio is frozen with its beta. An idea with no qualifying point is not tested.
- **Test:** holdings from January 2017 to 16 December 2026, used once.
- **Judged beyond the market:** each rule's monthly return minus its frozen beta times Nifty futures' monthly excess return.
- **Checks on the test:** twice the costs; 2017 to 2021; 2022 on.

## The ideas

48. **Momentum** (Jegadeesh and Titman 1993; for India, Sehgal and Balakrishnan 2002): buy the N stocks with the highest return over the past L months, leaving out the latest month. Monthly. Grid: L 6, 12; N 20, 40 (4 points).
49. **Low volatility** (Ang, Hodrick, Xing and Zhang 2006; Baker, Bradley and Wurgler 2011): buy the N stocks with the lowest standard deviation of daily returns over the past W days. Monthly. Grid: W 60, 250; N 20, 40 (4).
50. **Delivery share** (my own, from a statistic NSE publishes for each stock): the share of traded quantity that went to delivery rather than being squared off the same day. Score each stock by its mean delivery share over the last 20 trading days less its mean over the last 250. Buy the N stocks with the largest rise, or the N with the largest fall. Monthly. Grid: rise or fall; N 20, 40 (4). A stock needs a delivery figure on at least 15 of the last 20 days and 200 of the last 250.
51. **Last month's losers** (Jegadeesh 1990): buy the N stocks with the lowest return over the past month. Monthly. Grid: N 20, 40 (2).
52. **Near the 52-week high** (George and Hwang 2004): buy the N stocks whose close is nearest their highest close of the past 250 days. Monthly. Grid: N 20, 40 (2).
53. **Cheap or dear shares** (my own random idea, after the lottery-stock findings of Kumar 2009): buy the N stocks with the lowest share price in rupees, or the N with the highest. Monthly. Grid: lowest or highest; N 20, 40 (2).

That is 18 grid points across 6 ideas.

## Data

- **Share prices:** NSE's capital market bhavcopy for every trading day in round 5's Nifty calendar from 1 October 2007 to 16 December 2026, from nsearchives.nseindia.com. The old format runs to 5 July 2024 (`content/historical/EQUITIES/{year}/{MON}/cm{dd}{MON}{year}bhav.csv.zip`), and NSE's new format after (`content/cm/BhavCopy_NSE_CM_0_0_0_{yyyymmdd}_F_0000.csv.zip`).
- **Delivery:** NSE's daily security-wise delivery file (`archives/equities/mto/MTO_{ddmmyyyy}.DAT`) for the same days, joined to ISINs through the same day's bhavcopy by symbol and series.
- **Missing files:** a day without a share price file is skipped for every stock. A day without a delivery file counts as a missing delivery figure. Both counts are reported.
- The md5 of each file goes into `results/round8/source_md5.json`. The files are not committed.

If a source turns out to be unusable before the fit is run, the idea that needs it is dropped in a commit that says so, and the bar stays at 53.

## What gets reported

For each idea: the grid, the frozen point and its fit numbers. For each tested rule: the test return a year beyond the market, Sharpe, years up, p, the worst month, the three checks, and how many stocks it held on average and how much it traded a year.

## What this round cannot show

- **Closing prices are not fills.** 0.10% of slippage is fair for the 200 most traded stocks in normal markets but not in a crash.
- **No dividends** in the share returns.
- **The universe is the 200 most traded stocks.** Smaller stocks, where some of these effects are said to be larger, are left out because they cost more to trade.

## Amendment before the fit (17 December 2026)

NSE's share price files before late 2010 have no ISIN column. On those days a stock is followed by its symbol and joined to the ISIN that symbol carries on the first day the files have one. A stock that changed its symbol before then appears as two stocks, each with a shorter history, which the 230-day rule keeps out of the universe until it has enough prices. This was found from the files' column headers, before any return was computed or any rule was run.

## Second amendment before the fit (17 December 2026)

Exchange-traded funds also trade in NSE's EQ series, and some of them, such as liquid funds, trade a great deal and barely move. They are not company shares, so a stock is eligible only if its ISIN starts with INE (an Indian company's shares), or, before ISINs appear in the files, if its symbol was never joined to an ISIN of another kind. This was found from one file's first rows, before any return was computed or any rule was run.

## Third amendment before the fit (17 December 2026): splits and bonuses

The plan assumed that NSE's previous close is adjusted on the day a stock goes ex for a split or bonus. The data check showed it is not. It found 3,089 daily moves beyond 40% (0.038% of stock days, against the plan's limit of 0.01%). In each of the 152 that fell on stocks in the universe, the file's previous close was simply the day before's close, and most were splits and bonuses (Titan in June 2011, SBI in November 2014, Infosys in December 2014 and June 2015). Splits and bonuses whose price ratio is within 40%, such as a 1-for-2 bonus, would have counted as real losses.

So, before any rule is run:

- **Splits and bonuses come from Yahoo Finance's split events** for every stock that is ever in the universe, looked up by its latest NSE symbol. The universe depends only on series, price counts and traded value, so it does not change with this adjustment.
- **Each event is applied** on the trading day within 3 days of Yahoo's date where the day's close over the previous close is within 25% of the event's price ratio, by dividing that day's previous close by the ratio. Events that match no day are counted and left out.
- **Moves beyond 40% that remain are still set to zero**, as planned.
- **The check is rerun on the stock days a rule could hold** (stocks eligible at the previous month end): moves beyond 40% there must be under 0.01%. The share over all stocks is still reported. It also counts listing days, where the previous close is the issue price (about 600 of the 3,089), and thinly traded stocks outside the universe.

If the rerun check fails, round 8 stops before the fit and says so.

## Fourth amendment before the fit (17 December 2026): new ISINs after splits

While matching Yahoo's events, 193 of the 549 that fall inside the data found no price for the stock on that day. When an Indian company changes its share's face value, the share gets a new ISIN on the ex-date. Followed by ISIN alone, the old share would look delisted (and be sold at a 30% loss if held) while the new one starts with too little history to be eligible for a year. So an ISIN that starts trading on the day after another ISIN with the same symbol stopped is joined to it as one stock. Yahoo's events are then applied to the joined stock. The universe is rebuilt with the joined histories, Yahoo's events are fetched for any stock that is newly eligible, and the data check is run again. No return of any rule has been computed.

## Correction after the test (17 December 2026): the hedge counted futures carry as a gain

This was found after the one test had run, so it is reported as a mistake and not as an amendment.

The book bought shares with cash and shorted Nifty futures, but the code charged the hedge with Nifty futures' excess return (spot Nifty less 5% a year of carry) instead of spot Nifty's return. A basket that moved exactly with Nifty therefore earned about 5% a year from nothing. Round 6, which built the same kind of book, hedged against spot Nifty and was not affected. A unit test built its toy market with the same series for spot and futures, so it could not see the difference.

With that error the test results, committed exactly as run, showed low volatility passing (5.8% a year beyond the market, p 0.00006). They are kept in `results/round8/as_run_with_carry_error/`. Nothing in them should be read as a result.

The fix hedges against spot Nifty, so a basket that moves with Nifty earns nothing over cash, and adds a test that fails on the old code. Nothing else changes: the same grid, the same qualifying rule, the same freeze and the same bar. The fit, freeze and test are then run again on the fixed code. The test years have now been seen once, so the rerun is not a clean out-of-sample test, but the fix makes every rule worse by roughly the same amount and was not chosen by looking at any rule's result.
