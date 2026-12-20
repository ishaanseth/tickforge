# Round 135 plan: Nifty ETFs bought at a discount, hedged with Nifty futures

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). Only which ETFs appear
in the share files and how much they trade was looked at before this plan; no premium, discount or return was
computed.

## Where the idea comes from (METHOD rule 3)

Petajisto (2017, Financial Analysts Journal, "Inefficiencies in the Pricing of Exchange-Traded Funds") found that US
ETF prices stray from their net asset values and drift back, so that buying the cheapest ETFs against the most
expensive earned large returns before costs. Indian ETFs on the Nifty 50 are many, mostly retail-traded and often
thin, and their market makers are few, so their closing prices can stray from the index for days. Buying an ETF when
it closes unusually cheap against the Nifty, and selling Nifty futures against it, should earn the return of the
price drifting back, with little market risk. No round has traded ETFs against their index. This idea is my own
reading of that paper, not chosen from a test-year result of this project, so it is idea 225, with a real fit.

## The bar (METHOD rule 4)

224 tests so far; round 135 adds 1 idea, so **225 tests**, and the bar is **0.05 / 225 = 0.000222**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- NSE's daily share files in `data/nsecm/cm/` (EQ series): each security's close, previous close (which NSE adjusts
  on split and bonus days) and rupees traded; daily return = close / previous close - 1.
- The Nifty 50 close and round 5's Nifty futures returns (index return less a 5% a year carry) from `data/india/`.
- A signal read at the close of day t uses files up to day t; the ETF is bought and the futures sold at the close of
  day t + 1 (rule 1).

## Which securities count as Nifty ETFs (point in time, rule 2)

No list is typed in. On each day t, an EQ security counts as a Nifty tracker if, over the 60 share-file days ending
at t (at least 55 with a return for both it and the Nifty), the correlation of its daily returns with the Nifty's is
at least 0.99 and the slope of its returns on the Nifty's is between 0.95 and 1.05, and its median rupees traded over
the last 20 days is at least Rs 50 lakh. Days on which a security's return differs from the Nifty's by more than 3%
are treated as bad data: that day is left out of every window, and the security is not traded for 20 days after it.

## The signal (fixed now)

For each tracker, R = the running product of (1 + its return) / (1 + the Nifty's return) over valid days, and
d = log R at t less the mean of log R over the 20 share-file days ending at t (at least 18 valid). An ETF is **cheap**
when d < -k.

## The book (fixed now)

On each day, every cheap tracker is bought at the close of day t + 1 and held for H share-file days, against a short
Nifty futures position of the same value. Open positions share the capital equally each day; a tracker signalled
again while held has its exit moved H days on. The day's return is the average over open positions of the ETF's
return less the Nifty futures' return; with none open the book is in cash and earns 0.

Costs per rupee, each time a position opens and closes: on the ETF, NSE's charges, the SEBI fee and GST as round 8,
stamp duty of 0.015% on the buy, STT of 0.001% on the sale (the rate for ETF units), and slippage of 0.05% on each
side; on the futures, round 5's Nifty costs (STT 0.05% on the sale, which is above today's rate, and 0.01%
slippage). These are fixed now and doubled and times 1.5 in the checks.

Judged beyond the market with a fit-year beta, frozen, as in other rounds (the book should have a beta near 0).

**Grid:** k = 0.25% or 0.5%; H = 1 or 5 days. 4 settings.

## Data check (before any fit)

On the fit years, at least one tracker must be found on 90% of days, and at least 90% of fit months must hold a
position on some day for the k = 0.25%, H = 5 setting; otherwise the round stops. A setting that fails the month test
is not fitted.

## Fit and test

- Fit on January 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of months with no position; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
