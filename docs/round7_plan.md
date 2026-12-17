# Round 7 plan: selling Nifty options, with NSE's own prices

Written and committed before any option price was downloaded. No option data has been read.

## Why this round

Rounds 5 and 6 tried to predict where Indian prices go, and found nothing that survives costs. Round 7 tests the best-known way to earn money on Indian exchanges without predicting direction: **selling Nifty options**, collecting the premium that option buyers pay for protection and for lottery-like payoffs (the volatility risk premium; Carr and Wu 2009, Bakshi and Kapadia 2003). It is a payment for bearing crash risk, so a pass here would show a premium that exists, not a free lunch, and the write-up will say so.

## The goal and the bar

Rounds 1 to 6 made 41 tests. Round 7 adds 6 ideas, so **47 tests**, and a rule passes only if, on the unseen test years:

- its mean return per holding period beyond the market is positive,
- it makes money in more than half the calendar years, and
- its one-sided Newey-West p-value (6 lags, one return per monthly expiry) is below **0.05 / 47 = 0.00106**.

## Data

- **Option prices:** NSE's daily F&O bhavcopy files from `nsearchives.nseindia.com` (the old format to early July 2024, NSE's new format after). Only the files for each rule's entry days are downloaded. From each, the Nifty index options (`OPTIDX` / `IDO`, symbol `NIFTY`) are kept: expiry, strike, call or put, close price and contracts traded.
- **Nifty index closes, India VIX and the expiry calendar:** round 5's Yahoo download and code (data ending 16 Dec 2026).
- An option counts as priced on a day only if it traded at least one contract that day and its close is positive. If an entry day's file is missing, the rule skips that month.

## What is traded

Every rule sells (and, for the wings of idea 44, buys) **monthly** Nifty options at the close of its entry day and holds them to expiry. The monthly contract is the latest expiry in the target month listed in the entry day's file. At expiry each option pays its intrinsic value against the **Nifty close on expiry day** (NSE settles index options at that close).

Returns are per rupee of Nifty notional: P&L in index points divided by the Nifty close on the entry day. A short straddle needs margin of roughly 10% to 15% of notional, so returns on margin would be about 7 to 10 times larger; the scale changes neither the Sharpe ratio nor the p-value.

## Costs, at 2026 rates for every period

From Zerodha's charges page (read on 17 Dec 2026), per option leg:

- **STT:** 0.15% of the premium on a sale; 0.15% of the intrinsic value on a bought option that expires in the money.
- **NSE transaction charge:** 0.03553% of the premium, plus 18% GST.
- **Stamp duty:** 0.003% of the premium on a purchase.
- **SEBI fee:** Rs 10 per crore of premium, plus 18% GST.
- **Brokerage:** Rs 20 an order, taken as one lot of 75 units: Rs 0.27 an index point per leg, plus 18% GST.
- **Slippage:** half a spread, taken as **1% of the premium or Rs 0.50 an index point, whichever is larger**, at entry only (expiry settles at the official close).

The test also reports results at twice all these costs. Idea 47 also pays round 5's futures charges on its hedge trades and its 5% a year carry.

## Timing

- **After expiry:** enter at the close of the first trading day after a monthly expiry, selling the next monthly contract (about a month to run).
- **Ten days before:** enter at the close ten trading days before a monthly expiry, selling that contract (about two weeks to run).
- Strikes are chosen from the Nifty close on the entry day, which the options' own closes trade against.

## Fit and test

- **Fit:** holding periods whose expiry falls in January 2009 to December 2016. Idea 46 needs India VIX, which starts in March 2008, so every idea starts with the January 2009 expiry and they share one window.
- **Test:** expiries from January 2017 to November 2026, used once. The December 2026 expiry falls after the data end.
- **Beta:** each period's return is judged beyond the market by subtracting a beta, estimated on the fit periods and frozen with the rule, times Nifty futures' excess return over the same holding period.
- A grid point **qualifies** if its Newey-West t-statistic on the fit periods is at least 2 and it made money in more than half the fit years. Among qualifiers, the one with the highest fit Sharpe ratio is frozen in a commit. An idea with no qualifier is not tested.
- The test reports, as descriptions only: twice the costs, 2017 to 2021, 2022 onwards, and the worst single period.

## The six ideas

42. **Short straddle:** sell the call and put at the strike nearest the Nifty close. Grid: after expiry or ten days before (2 points).
43. **Short strangle:** sell the put at the listed strike nearest 1 − x times the Nifty close and the call nearest 1 + x times it. Grid: x 3%, 5%; after expiry or ten days before (4).
44. **Iron condor** (defined risk): the strangle of idea 43, plus buying the put nearest 1 − x − 3% and the call nearest 1 + x + 3%. Grid: x 3%, 5%; after expiry (2).
45. **Put writing** (like the CBOE PutWrite index): sell one put, at the money or nearest 5% below. After expiry (2).
46. **Straddle only when insurance is dear** (my own timing rule): sell the after-expiry straddle only when India VIX at the entry close is at least r times the Nifty's realized volatility over the past 20 days, otherwise stay out. Grid: r 1.0, 1.2 (2).
47. **Delta-hedged straddle:** the after-expiry straddle, with its direction hedged at each close by Nifty futures, using the Black-Scholes delta at the volatility implied by the entry prices. Grid: hedge every day or every Friday (2).

That is 14 grid points.

## What this round cannot show

- **Closing prices are not fills.** A day's last trade can sit away from the bid and ask at the close; the 1% slippage and the doubled-cost check are the guard.
- **No intra-month risk control.** Rules hold to expiry; a real seller facing a margin call mid-month might have been forced out at a worse price.
- **Crash risk.** Selling options loses heavily in crashes. Results will show the worst single period beside the average.
