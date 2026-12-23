# Crypto round C10 plan: short-term reversal and volume shocks across Binance coins

Written and committed before any return was computed. Same method as C1 to C9 ([`METHOD.md`](METHOD.md)): long or cash,
0.3% a side on every change in weight, Indian tax figures beside, one test January 2021 to November 2026. Data: the
Binance daily candles of round C6 (792 USDT pairs, delisted pairs included; stablecoins, fiat, pegged pairs and
leveraged tokens left out as there).

## Universe and book (unchanged from C6 and C8)

Each Sunday (UTC) the universe is the 30 coins with the largest median daily USDT volume over the last 30 days, among
eligible coins with at least 90 days of candles. Five coins are picked, equal weight, from data up to Sunday's close,
traded at Monday's close and held for a week. A coin's last close is its exit if it stops trading while held.

## The ideas (crypto ideas 24 and 25)

24. **Short-term reversal (long only):** hold the 5 coins with the **lowest** return over the last 7 days (Sunday's
    close against the close 7 days earlier). Losers of the past week are bought on the view that they bounce back.
25. **Attention / volume shock:** hold the 5 coins with the highest ratio of the mean daily USDT volume over the last
    7 days (Sunday and the 6 days before) to the median daily USDT volume over the 60 days before those 7. The 7-day
    mean needs all 7 days and the 60-day median all 60; a coin with a zero or missing prior median is skipped.

Ties are broken by the order of the universe (larger volume first). With fewer than 5 coins that have a score, the
book is not changed that week (as in C6).

## Windows

Fit October 2018 to December 2020 (as C8, because Binance listed too few USDT coins with 90 days of history before
September 2018); one test January 2021 to November 2026, only for an idea that qualifies on the fit (Newey-West t of at
least 2 and more than half the calendar years 2018, 2019, 2020 up).

## Data check (before any fit)

As C8: return correlation of Binance BTCUSDT with Yahoo's BTC-USD at least 0.98 and closes within 3% on 99% of days
over the fit, and at least 15 eligible coins on at least 90% of the fit Sundays.

## The bar

Crypto ideas 24 and 25. Three crypto ideas run in parallel in this batch, so the count is 26 and the bar is
**0.05 / 26 = 0.0019**, with the 6-month block bootstrap and the 1.5-times-costs check. Before costs, Bitcoin
buy-and-hold, turnover and the after-tax figures are reported beside each result.
