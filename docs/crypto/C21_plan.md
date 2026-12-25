# Crypto round C21 plan: funding spread between the coin-margined and the USDT-margined perpetual of the same coin

Written and committed before any return, funding spread or P&L of this idea was computed. The only things looked at
before writing it were which coin-margined (CM) files exist on Binance's public data site (probed file by file) and
the first funding date of each USDT perpetual already on disk.

## Where the idea comes from (rule 3)

From fresh research on 25 December 2026: the same coin trades on Binance as two perpetuals with separate margin
pools, the USDT-margined one (held mostly by levered USDT speculators) and the coin-margined, inverse one (held
mostly by coin holders, miners and funds hedging coin they own). Funding on each is set by its own premium, so the
two funding rates can differ for a while. No earlier round compared the two margin pools: C12 and C13 traded spot
against the USDT perpetual, and every other crypto round used spot or USDT perpetuals only. No test-year result
shaped this idea. It is crypto idea 36; rounds C19 to C22 run in parallel, so the bar is **0.05 / 37 = 0.00135**.

## Data

All from data.binance.vision (allowed by the owner for this round), cached in `data/crypto/binance_cm_perp/`
(outside git):

- CM perpetual daily candles (`futures/cm/monthly/klines/{COIN}USD_PERP/1d/`), August 2020 to November 2026.
- CM perpetual funding-rate files (`futures/cm/monthly/fundingRate/`), which exist only from July 2022.
- CM premium-index one-minute candles (`futures/cm/monthly/premiumIndexKlines/{COIN}USD_PERP/1m/`), which exist from
  November 2020, fetched to December 2022.
- USDT perpetual candles and funding already on disk (`data/crypto/binance_um/daily.npz`, `funding.npz`).

The candidate coins are those found to have CM perpetual files and a USDT perpetual: BTC, ETH, BNB, XRP, ADA, LINK,
LTC, DOT, BCH, EOS, TRX, ETC, FIL, DOGE, UNI, XLM, THETA, EGLD (CM perpetuals by mid 2021), and SOL, AVAX, MATIC,
ATOM, AXS, SAND, MANA, NEAR, FTM, ALGO, APE, GMT, OP, XTZ, GALA, ROSE, ENS, CHZ, APT, AAVE, VET, ZIL, RUNE, CRV, XMR,
plus LUNA, ICP, KSM and WAVES if their files exist. A missing file (HTTP 404) means no data for that coin and month.
The site gives no file listing here, so files are fetched by name.

### Rebuilding CM funding before July 2022

Binance's published funding formula (Binance support FAQ "Introduction to Binance Futures Funding Rates", stated
here from that page as last read; not fetched again in this round, since only data.binance.vision may be opened):

- funding rate F = P + clamp(I − P, −0.05%, +0.05%), with interest rate I = 0.01% per 8-hour interval;
- P, the average premium index of the interval, is a time-weighted average of the premium-index samples taken
  through the 8 hours before the settlement, weighted 1, 2, ..., n (later samples weigh more);
- settlements at 00:00, 08:00 and 16:00 UTC.

The rebuild uses the close of each one-minute premium-index candle whose open time is in the 8 hours before the
settlement (n up to 480; Binance itself samples every 5 seconds), weighted 1..n in time order, and no rate cap (any
cap would bind only in extreme minutes; the check below shows whether that matters). A settlement with fewer than 240
minute candles is left missing. Rebuilt rates are used for every settlement before the coin's first real funding file
month; real rates from then on.

## The rule (one idea, three hurdles)

Days are UTC days; a day's close is 00:00 UTC of the next day. Funding a position holds over day d's close-to-close
return is the funding settled after day d − 1's close up to day d's close (C12's `funding_arrays`); funding known at
day t's close is what settled before it (a settlement exactly at the close counts from the next day).

1. **Eligible on day t:** the coin has a CM and a USDT perpetual close on day t, its CM perpetual has at least 30 daily
   closes up to day t, and both funding series have at least one settlement known on each of days t − 6 .. t.
2. **Signal at day t's close:** f_UM and f_CM, each the mean daily funding over days t − 6 .. t (sum of known rates
   over the 7 days / 7). Spread s = f_UM − f_CM. Direction d = +1 when s > 0 (short the USDT perpetual, long the CM
   perpetual), −1 when s < 0.
3. **Hurdle:** a round trip costs 0.07% a side on each leg, so 0.14% of the coin's gross notional; the funding
   collected per day is |s| / 2 of gross. Amortised over an expected hold of H days the trade pays when
   |s| > T = 0.0028 / H per day. **Grid: H in {30, 14, 7} days**, so T = 0.0093%, 0.020%, 0.040% a day (3.4%, 7.3%,
   14.6% a year of spread).
4. **Entry and exit (fixed hysteresis):** flat coin enters in direction d when |s| > T. A held coin stays while the
   sign of s is unchanged and |s| > T / 2; otherwise it exits, and enters the other way at once if |s| > T with the
   other sign. A coin that stops being eligible exits.
5. **Book:** each day, the n coins held share the gross notional equally: 1 / n gross each, 1 / (2n) on each leg, so
   the legs are equal in US dollars. No coin held: cash, zero return. **Trade at day t + 1's close**, so the position
   from day t's signal earns day t + 2's return.
6. **P&L per coin and day, on gross notional:** (1 / (2n)) × d × [(r_CM − r_UM) + (paid_UM − paid_CM)], with r the
   perpetual's close-to-close return in US dollars (USDT taken at par) and paid the funding settled over the day.
   For the inverse CM leg, a fixed US-dollar number of contracts makes its US-dollar P&L equal to notional × r_CM;
   that P&L and the funding arrive in coin, so the coin balance is swept daily to hold the leg's US-dollar value.
7. **Costs, 0.07% a side, on each leg:** on the change in each leg's target weight, plus the daily rebalance that
   holds each leg's US-dollar value (|leg weight × r| on each leg each day: the coin sweep on the CM leg, the quantity
   change on the USDT leg). Costs are charged on the day of the close they trade at.
8. **Monthly returns** compound the daily returns on gross notional.

## Windows

Fit from 1 June 2020 or, if later, from the first day of the month after the first day on which at least 5 coins are
eligible (the CM perpetuals start in August 2020 and the premium-index files that the rebuild needs in November
2020, so the fit cannot start before December 2020; the start is fixed by data coverage, never by returns), to
31 December 2022. **One test on 1 January 2023 to 30 November 2026**, only if a setting qualifies.

Qualify on the fit (METHOD): Newey-West t of at least 2 and more than half the calendar years up. Among qualifying
settings, freeze the one with the best Sharpe; none, no test. The test is judged by rule 4 (one-sided Newey-West p and
6-month block bootstrap p below 0.00135, positive at 1.5 times costs with p below 0.05, more than half the years up).

## Data check (counted if it fails; then record and stop)

1. **Rebuild against the real files, July to December 2022:** every settlement where both a rebuilt and a real CM
   rate exist, pooled over coins. Pass needs a correlation above 0.8. Reported beside: the mean error, the mean
   absolute error, the correlation per coin and the correlation of the 7-day mean daily funding (the signal's input).
2. **Coverage:** at least 5 eligible coins on at least 80% of the fit's days.

## Reported beside (not judged)

Returns before costs; the funding part and the price part (r_CM − r_UM, which carries the USDT / US-dollar drift)
separately; average coins held and share of days invested; turnover; a Bitcoin-only version (same rule, BTC alone);
the share of held coin-days in each direction; and the Indian-tax view: 30% of each positive week's gain with no
relief for losing weeks, and with 1% TDS on the US-dollar value of every sale (every selling trade on either leg,
treated as lost: the worst case; with TDS recovered at the year's end the 30% view is the answer).

## Outcome (added after the data check; the rules above are unchanged)

**The data check failed, so nothing was fitted or tested; the idea still counts (crypto idea 36).** The rebuilt CM
funding matched the real files from July to December 2022 with a pooled correlation of **0.683** over 23,024
settlements of 43 coins (0.684 with the duplicate rows in the ADA and ROSE files dropped), below the 0.8 the plan
asks ([`../../results/crypto/C21/data_check.json`](../../results/crypto/C21/data_check.json)). Coverage passed (at
least 5 eligible coins on 95% of the fit's days from 1 December 2020; median 20).

Why, from the descriptive notes ([`data_check_notes.json`](../../results/crypto/C21/data_check_notes.json)), which
do not change the verdict: the rebuild tracks most coins closely (median correlation per coin 0.997; 0.998 pooled
without the 1% largest errors; 0.946 for the 7-day mean that the signal uses), but it has no rate cap and no other
exchange-side adjustments. In the FTX collapse (9 to 11 November 2022) the real SOL rate sat at the −2.5% cap while
the rebuild reached −20%, and on 26 December 2022 ZIL and VET paid rates the premium index does not explain; CRV's
first weeks also miss. Those few settlements carry the pooled correlation. Adding a cap or dropping such settlements
now would be changing the rebuild after seeing it fail, so the round stops here as the plan says.
