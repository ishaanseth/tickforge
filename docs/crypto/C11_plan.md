# Crypto round C11 plan: "altcoin season" rotation between Bitcoin and the big altcoins

Written and committed before any return was computed. Same method as C1 to C9 ([`METHOD.md`](METHOD.md)): long or cash,
0.3% a side on every change in weight, Indian tax figures beside, one test January 2021 to November 2026. Data: the
Binance daily candles of round C6 (792 USDT pairs, delisted pairs included; stablecoins, fiat, pegged coins and
leveraged tokens left out as there).

## Where the idea comes from

"Altcoin season" is a staple of crypto social media: when the large altcoins have been beating Bitcoin, money is said to
keep rotating out of Bitcoin into them, and when they lag, it goes back to Bitcoin. Traders follow a simple switch
between the two.

## The idea (crypto idea 26)

Each Sunday close t (UTC), using closes up to t only:

- **Alt basket:** the 10 coins with the largest median daily USDT volume over the last 30 days, among C6's eligible
  coins (not left out, not pegged, at least 90 days of candles, a close on day t), excluding BTCUSDT.
- Compare the basket's equal-weight return over the last L days (the mean of each coin's close(t) / close(t - L) - 1;
  a coin without a close at t - L is left out of the mean) with BTCUSDT's return over the same L days.
- If the basket beat Bitcoin, hold the basket in equal weight; otherwise hold Bitcoin. Traded at Monday's close (t + 1),
  held over days t + 2 to t + 8, as in C6. If fewer than 10 coins are eligible on a Sunday, hold Bitcoin that week.

**Grid:** L in {30, 60} days. The setting is chosen on the fit by the best Sharpe among the settings that qualify; if
neither qualifies, nothing is tested. The two settings together count as one idea.

**Described beside (not judged):** Bitcoin buy-and-hold, and an always-hold-the-basket book (the same top-10 basket,
re-formed each Sunday, held every week).

## Data check (before any fit)

1. As C8 (round C7's check over the fit window October 2018 to December 2020): Binance BTCUSDT's daily return
   correlation with Yahoo's BTC-USD at least 0.98, closes within 3% on at least 99% of days, and at least 15 eligible
   coins on 90% of fit Sundays.
2. At least 10 eligible non-BTC coins (with a finite 30-day median volume) on at least 90% of the fit Sundays.

## Windows and the bar

Fit October 2018 to December 2020 (as C8: Binance had too few USDT coins before then); test January 2021 to November
2026. Crypto idea 26, so the bar is **0.05 / 26 = 0.0019**, with the 6-month block bootstrap and the 1.5-times-costs
check. Qualify with a Newey-West t of at least 2 and more than half the calendar years (2018, 2019, 2020) up.
