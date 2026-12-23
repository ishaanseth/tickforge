# Crypto round C6 plan: momentum and low volatility across Binance coins

Written and committed before any Binance prices were looked at. Ishaan allowed Binance's public data site
(`data.binance.vision`) on 23 December 2026. Same method as C1 to C5 ([`METHOD.md`](METHOD.md)): long or cash, 0.3% a
side on every change in weight, one test January 2021 to November 2026, Indian tax figures reported beside.

## Data

Binance's daily candles for every pair quoted in USDT in its public monthly files, including pairs Binance later
delisted (the file list keeps them, for example LUNAUSDT, BCCUSDT and VENUSDT), so the universe has no survivor bias
from today's listings. Left out: stablecoins and fiat (USDC, BUSD, TUSD, USDP, PAX, DAI, FDUSD, EUR, GBP, AUD, TRY and
the like, and any pair whose 30-day price range stays within 2% of 1), and leveraged tokens (names ending UP, DOWN,
BULL, BEAR). A coin's last close is its exit if it stops trading while held; that flatters delistings slightly and is
noted with the result.

**Data check (before any fit):** Binance's BTCUSDT daily close is within 1% of Yahoo's BTC-USD close on at least 99% of
days in 2018 to 2020.

## The ideas (crypto ideas 16 and 17)

The universe on each Sunday is the 30 coins with the largest median daily USDT volume over the last 30 days, among
those with at least 90 days of candles. Books are equal weight, set from closes up to Sunday (UTC) and traded at
Monday's close, held for a week.

16. **Momentum** (Liu, Tsyvinski and Wu, 2022): hold the 5 coins with the largest return over the last 21 days.
17. **Low volatility:** hold the 5 coins with the lowest volatility of daily returns over the last 30 days.

## The bar

17 crypto ideas so far, so the bar is **0.05 / 17 = 0.0029**, with the 6-month block bootstrap and the 1.5-times-costs
check. Fit January 2018 to December 2020; qualify with a Newey-West t of at least 2 and more than half the calendar
years up. Holding Bitcoin, before costs and the Indian-tax figures (each coin's sales taxed at 30% of their gain, 1%
TDS) are reported beside.
