# Round 12 plan: selling option premium on Indian stocks

Written and committed before any stock option price was used for a return. Round 10 read stock options on each monthly expiry day to build signals (implied volatility spread, skew, put-call ratio), so their implied volatilities on those days have been computed, but no stock option was ever priced as a trade, held, or valued at exit.

## Why this round

Eleven rounds and 66 tests have found nothing that passes. The only rules that came close sold option premium: round 7's delta-hedged Nifty straddle (2.9% a year of notional, p = 0.012) and round 9's Nifty weekly version (3.4% a year, p = 0.0033, up in all 8 years). Their weakness was size: one index, one position a month, so the p-value could not get small enough.

Single-stock options give many positions a month. If the premium that buyers pay for options on Indian stocks is as reliable as Nifty's, a book of 20 to 50 hedged short straddles diversifies the stock-specific moves and could earn the same premium with far less noise. The US evidence says it might not: Driessen, Maenhout and Vilkov (2009) find that most of the index premium is a price of correlation risk, and individual stock options carry much less of it, while Bakshi and Kapadia (2003) find a smaller but negative delta-hedged return for stock options too. Goyal and Saretto (2009) find that the cross-section of US stock options is mispriced: options whose implied volatility is far below the stock's recent realised volatility earn more than those far above. Round 12 tests all three on NSE.

## The goal and the bar

Rounds 1 to 11 made 66 tests. Round 12 adds 3 ideas, so **69 tests**, and a frozen rule passes only if, on the test periods:

- its mean return is positive,
- it makes money in more than half the calendar years, and
- its one-sided Newey-West p-value (6 lags, one return per period) is below **0.05 / 69 = 0.000725**,

all judged beyond the market (the return less the frozen beta times the Nifty futures return over the same period).

## Data

- NSE's daily F&O files already downloaded for rounds 9 and 10 (`data/nsefo/`, round 9's md5s). From the file of each period's entry and exit days, every stock option of the period's expiry: strike, call or put, close, settlement price, contracts traded, open interest.
- Round 10's cache of stock futures (daily) and of each expiry day's next-expiry stock options (for the universe and the signals), and round 8's split-adjusted share returns (for realised volatility).
- Nifty, for the market return, as in round 10.

## Periods and trading

- **Periods:** round 10's monthly periods. Signal day: each monthly expiry day. **Entry:** the close of the next trading day. **Exit:** the close of the trading day before the next expiry, so that no option or future goes to expiry. Since 2019, Indian stock options and futures held to expiry are settled by delivery of the shares, which brokers do not let most clients take; closing a day early is what traders do.
- **Universe:** on the signal day, the 100 stocks with the largest total open interest in options of the period expiry (round 10's cache). Only information from the signal day and before is used to choose stocks.
- **The straddle:** at entry, the call and the put at the strike nearest the period future's close, both traded that day with a positive close. A stock without such a pair at entry is not held that period. At exit, each leg is valued at its close if it traded, else its settlement price, else its value against the future's close. A held stock is never dropped for lack of an exit price.
- **The delta hedge:** round 7's rule. The straddle's implied volatility at entry (Black-76, the period future's close as the forward, undiscounted, calendar days to expiry over 365); at every close from entry to the day before exit, hold period futures against the position's Black-76 delta at that volatility, re-set daily; closed at the exit close. Futures moves use round 10's prices and its corporate-action rule.
- **Return of one stock:** (premium sold less premium paid back plus the hedge's gain, less every cost) divided by the future's close at entry, i.e. per rupee of notional. A short straddle earns the sold premium; a long straddle the reverse.
- **Book return:** the mean over the stocks held. For a long-short book, the mean of the long straddles less the mean of the short straddles, per rupee of notional on one side.

## Costs, at 2026 rates

- **Options:** round 7's charges per rupee of premium (STT 0.15% on sales, NSE fees 0.03553%, stamp duty 0.003% on purchases, SEBI fees, GST 18% on fees and brokerage), brokerage of Rs 20 an order on Rs 10 lakh of notional, and **slippage of 2% of the premium each way, at least Rs 0.05 a share**. Stock options are much less liquid than Nifty's, whose round 7 slippage was 1%.
- **Hedge:** round 10's stock futures charges and 0.05% slippage on every rupee of futures traded, including the first trade and the close.
- The checks double every cost.

## The ideas

67. **Short hedged straddles** (Bakshi and Kapadia 2003): sell a delta-hedged ATM straddle on each of the K stocks with the largest option open interest. Grid: K 20, 50 (2). A period with fewer than K / 2 stocks held is held in cash and counted as skipped.
68. **Volatility gap** (Goyal and Saretto 2009): for each stock in the universe, the gap between its realised volatility (standard deviation of its last 63 daily share returns to the signal day, a year) and its ATM implied volatility on the signal day (round 10's implied volatilities for the period expiry: the mean of the call's and the put's at the strike nearest the future). Buy delta-hedged straddles on the N stocks with the largest gap and sell them on the N with the smallest. Grid: N 10, 20 (2). A period with fewer than 4N stocks with a gap and a straddle is held in cash and counted as skipped.
69. **Dearest options** (mine): sell delta-hedged straddles on the K stocks in the universe with the highest ATM implied volatility on the signal day. Grid: K 10, 20 (2). Skipped as in 67.

That is 6 grid points across 3 ideas.

## Fit, freeze and test

- **Fit:** periods with expiries from July 2016 to December 2020 (54 periods). A grid point qualifies if its return beyond the market has a Newey-West t of at least 2, more than half its fit calendar years are up and at most 10% of its fit periods are skipped. The qualifying point with the highest Sharpe ratio is frozen with its beta. An idea with no qualifying point is not tested.
- **Test:** periods with expiries from January 2021 to November 2026, used once.
- **Checks on each tested rule** (none can turn a fail into a pass): twice the costs; 2021 to 2023 and 2024 to 2026 separately; no market adjustment; for 68, the long and short sides separately; the worst period; the share of the return from the option legs and from the hedge.

## Data check, before the fit

Over the fit periods at the smallest grid size: the share of chosen stocks with a traded ATM pair at entry, and the source of exit prices (traded close, settlement price, value against the future). **The check fails** if fewer than 80% of chosen stocks have a straddle at entry in more than 10% of fit periods, or if more than 10% of exit legs are valued against the future. Any fix is a committed amendment before the fit.

## Order of work

1. This plan, committed.
2. Code and unit tests, committed.
3. Read the entry and exit days' options, and run the data check.
4. Fit and freeze, committed.
5. Test once, committed as run.
6. Write-up in the README, whatever the results.
