# Round 10 plan: what India's stock futures and options say about the shares

Written and committed before any stock future or stock option price was read. Round 9 downloaded NSE's daily F&O files for every trading day since May 2016, but its code kept only Nifty and Bank Nifty index options; no stock future or stock option row has been parsed or looked at. Share prices from NSE's cash files were used in round 8, so the test years' share prices have been seen, but not any of the signals below.

## Why this round

Nine rounds and 57 tests have found nothing that passes. The nearest misses (round 7 and 9's hedged straddle) earn about what they pay in costs. Round 8 showed that the usual price-based stock signals (momentum, low volatility, reversal) do not survive in liquid Indian large caps.

This round asks whether the derivatives market knows something about a stock before its price moves. In the US, option prices predict the next month's stock returns: stocks whose calls are dear relative to their puts beat those whose puts are dear (Cremers and Weinbaum 2010), and stocks with a steep put skew do worse (Xing, Zhang and Zhao 2010). India has one of the world's largest single-stock futures and options markets, and nobody has published these tests on it to my knowledge. Two of the ideas are rules Indian traders use every day and that have no academic support (open-interest build-up and the put-call ratio), tried as the random ideas Ishaan asked for. One is my own.

Trading is done in stock futures, so the short side is real: India allows no overnight short sale of shares, but a short future is ordinary.

## The goal and the bar

Rounds 1 to 9 made 57 tests. Round 10 adds 5 ideas, so **62 tests**, and a frozen rule passes only if, on the test periods:

- its mean return is positive,
- it makes money in more than half the calendar years, and
- its one-sided Newey-West p-value (6 lags, one return per period) is below **0.05 / 62 = 0.000806**,

all judged beyond the market (the return less the frozen beta times the Nifty futures return over the same period), as in rounds 5 to 8.

## Data

- **NSE's daily F&O bhavcopy files** already in `data/nsefo/` and `data/nseopt/` (round 9's md5s), 1 May 2016 to 16 December 2026. From each day's file: every stock future (`FUTSTK` / `STF`) with symbol, expiry, close, settlement price, contracts or shares traded, and open interest. From the file of each signal day only: every stock option (`OPTSTK` / `STO`) with symbol, expiry, strike, call or put, close, traded and open interest.
- **Share prices:** round 8's split-adjusted daily share returns (`data/nsecm/`), used only to catch corporate actions in futures prices (below).
- **Nifty:** round 5's Nifty closes, for the market return.

## Periods and trading

- **Expiries:** stock futures are monthly. The expiry dates are the dates that stock futures expiring on that same day traded on.
- **Signal day:** each monthly expiry day. Every signal uses only that day's file and earlier ones.
- **Contract:** the stock future expiring at the next monthly expiry.
- **Entry and exit:** each stock is bought or sold at the close of the trading day after the signal day and held to its expiry, where it is closed at that day's close. One period per expiry, keyed by the month of its expiry.
- **Universe on a signal day:** stocks whose period contract has a settlement price that day. A stock is used by an idea only if the idea's signal can be computed for it.
- **Portfolio:** buy the N stocks with the highest score and sell the N with the lowest, equal rupees in each, weights drifting within the period. The return is per rupee of the long side (equal to the short side): the mean long return less the mean short return, less costs. Margin is not counted as capital, as in rounds 5 to 9's futures returns.
- **Daily returns of a held future** come from its close each day (its settlement price when it did not trade). **Corporate actions:** NSE adjusts stock futures for splits, bonuses and large special dividends. On any day where the future's move and the share's split-adjusted move from round 8 differ by more than 5 percentage points, the share's move is used for that day. Where no share return can be matched by symbol, a future's one-day move beyond 20% is set to zero. The data check counts both.
- **Thin periods:** a period where an idea has fewer than 4N stocks with a signal is held in cash (return 0) and counted as skipped. A grid point with more than 10% of its fit periods skipped cannot qualify.

## Costs, at 2026 rates

Per rupee traded, round 5's futures charges (Zerodha, December 2026): STT 0.05% on sales, stamp duty 0.002% on purchases, NSE fees 0.00183%, SEBI fees, Rs 20 an order on Rs 10 lakh, GST 18% on fees and brokerage. Slippage on stock futures is **0.05% each way** (five times Nifty's). Every position pays a buy and a sale every period. The checks double every cost.

## The ideas

Option-implied volatilities use Black-76 on each option's close with the same-expiry future's close as the forward, undiscounted, with calendar days to expiry over 365. An option counts if it traded, its close is above its intrinsic value against the future, and its implied volatility lies between 1% and 300%.

58. **Call-put volatility spread** (Cremers and Weinbaum 2010): for each strike between 90% and 110% of the future where both the call and the put count, the call's implied volatility less the put's; the score is their mean. Long high, short low. Grid: N 10, 20 (2 points).
59. **Put skew** (Xing, Zhang and Zhao 2010): the implied volatility of the put with strike between 80% and 95% of the future nearest 95%, less that of the call with strike between 95% and 105% nearest 100%. Long low skew, short high. Grid: N 10, 20 (2).
60. **Open-interest build-up** (an Indian trading-desk rule, a random idea): over the last W trading days, the change in the stock's total futures open interest across all expiries and the change in the period contract's price (close, or settlement price when not traded). Among stocks whose open interest rose, long the N whose price rose most ("long build-up"), short the N whose price fell most ("short build-up"). Grid: W 5, 20; N 10, 20 (4).
61. **Futures calendar spread** (mine): the annualised log gap between the stock future expiring the month after the period contract and the period contract itself, from their settlement prices. A high gap means traders pay more to hold the stock with leverage further out, or expect less dividend. Long high and short low, or the reverse. Grid: direction; N 10, 20 (4).
62. **Put-call ratio** (an Indian trading-desk rule, a random idea): put open interest over call open interest across every strike of the period expiry. Traders read a high ratio as bullish. Long high and short low, or the reverse. Grid: direction; N 10, 20 (4).

That is 16 grid points across 5 ideas.

## Fit, freeze and test

- **Fit:** periods with expiries from July 2016 to December 2020 (54 periods). A grid point qualifies if its return beyond the market has a Newey-West t of at least 2 and more than half its fit calendar years are up. The qualifying point with the highest Sharpe ratio is frozen with its beta. An idea with no qualifying point is not tested.
- **Test:** periods with expiries from January 2021 to November 2026, used once.
- **Checks on each tested rule** (none can turn a fail into a pass): twice the costs; 2021 to 2023 and 2024 to 2026 separately; the raw long-short return with no market adjustment; the long and short sides separately against the market; the worst period.

## Order of work

1. This plan, committed.
2. Code and unit tests, committed.
3. Parse the files into a cache and run the data check: periods found, stocks in the universe, signal coverage per idea, corporate-action replacements, unmatched symbols and zeroed moves. The check fails if more than 5% of held position-days have no matched share return or if any idea's signal covers fewer than 4N stocks in more than 10% of fit periods at N = 10. Any fix is a committed amendment before the fit.
4. Fit and freeze, committed.
5. Test once, committed as run.
6. Write-up in the README, with the results whatever they are.

## Amendment 1, before the fit: match futures to shares by each day's symbol

The first data check failed: 6.0% of held position-days had no matched share return, above the 5% limit. The code matched an F&O symbol to round 8's share columns by each share's latest symbol, so every stock that was later renamed (TATAMOTORS, MCDOWELL-N, CADILAHC, L&TFH, SRTRANSFIN, MOTHERSUMI, AMARAJABAT and 19 others) went unmatched. No return, signal or rule was looked at; only the list of unmatched symbols and their day counts.

The fix matches each futures symbol on each day to the share that carries that symbol in the same day's NSE share file, following a share across ISIN changes exactly as round 8 does. Nothing else changes: the same ideas, grid, costs, periods, limits and bar.
