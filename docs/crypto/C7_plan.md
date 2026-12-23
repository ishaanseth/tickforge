# Crypto round C7 plan: C6's two books with a data check suited to USDT prices

Round C6 failed its data check: Binance's BTCUSDT close was within 1% of Yahoo's BTC-USD close on only 86% of 2018 to
2020 days, because USDT itself traded 0.3% to 0.4% below the dollar in 2018 and 2019 (median gap −0.3% in 2018,
−0.4% in 2019, then within 0.1%). That check compared price levels in two currencies; what the books use is each coin's
return in USDT. Nothing in C6 was fitted, and no Binance return was looked at. C7 runs C6's two books unchanged
([`C6_plan.md`](C6_plan.md): the 30 coins with the most USDT volume each Sunday, 5 picked by 21-day momentum or by
lowest 30-day volatility, held a week from Monday's close, 0.3% a side, fit 2018 to 2020, test January 2021 to
November 2026) as two new ideas, counted again.

## Data check (before any fit)

1. Daily returns of BTCUSDT on Binance and BTC-USD on Yahoo correlate at least 0.98 over 2018 to 2020, and the two
   closes are within 3% of each other on at least 99% of those days.
2. At least 15 coins pass the universe filters (90 days of candles, not a stablecoin, fiat or leveraged token) on at
   least 90% of the fit Sundays.

## The bar

Crypto ideas 18 and 19, so the bar is **0.05 / 19 = 0.0026**, with the 6-month block bootstrap and the 1.5-times-costs
check.
