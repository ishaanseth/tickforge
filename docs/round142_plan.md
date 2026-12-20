# Round 142 plan: option-active stock futures in the week after expiry

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Hess (1982) found that US optioned shares fell in the option expiration week and recovered much of it in the
following week, as the pressure from unwinding, arbitrage and hedge changes faded; the recovery was larger for shares
with heavier option trading. Round 140 looked only at the expiry week itself (on its fit years). The week after
expiry is a different window that no round has traded. This idea comes from Hess's second finding and was not chosen
from a test-year result of this project, so it is idea 232, with a real fit.

## The bar (METHOD rule 4)

231 tests so far; round 142 adds 1 idea, so **232 tests**, and the bar is **0.05 / 232 = 0.000216**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- Round 10's daily stock futures and expiry calendar; round 136's stock option open interest.
- For each monthly expiry day E, the signal is read at E's close; positions open at the next close (E + 1, rule 1)
  in the futures of the next expiry and close 5 F&O days later (E + 6), always before that expiry.

## The score (fixed now)

Option activity = the stock's option open interest in options expiring after E over its futures open interest in
futures expiring after E, both on day E (in shares, calls plus puts); both must be positive. Higher is bought.

## The book (fixed now)

Each month the n stocks with the highest option activity bought and the n lowest sold in equal rupees from E + 1 to
E + 6, with round 10's daily futures returns and `side_cost10` once per side per month; with fewer than 4n scored
stocks the month is flat. Judged beyond the market (Nifty futures over the same days) with the fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Data check (before any fit)

The 54 fit months must have at least 4n scored stocks in at least 90% of months for n = 10, or the round stops.

## Fit and test

- Fit on periods whose next expiry falls in July 2016 to December 2020. A setting qualifies with a Newey-West t of at
  least 2, more than half the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen
  with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
