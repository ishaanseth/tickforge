# Round 125 plan: the dearest futures' carry, holding the shares and rolling the futures

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 10's
cache, round 8's share files and round 103's Yahoo dividend files, and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Round 124 found that buying the shares and selling the futures of the dearest stock futures beat the market's own
carry by 3.8% a year before costs on 2016 to 2020, with a t of 12, but that buying and selling the shares every month
cost about 5% a year. Arbitrage desks do not do that: they keep the shares and roll the futures, and sell the shares
only when a name stops paying. This round tests that version. It is chosen from round 124's **fit-year** result, so
its fit years are not blind and its fit is a formality (METHOD rule 3); round 124 tested nothing on 2021 to 2026, so
the test years are still clean for it, and the test is the real evidence. It is idea 215.

## The bar (METHOD rule 4)

214 tests so far; round 125 adds 1 idea, so **215 tests**, and the bar is **0.05 / 215 = 0.000233**, with the
bootstrap and 1.5-times-costs checks.

## The trade (fixed now)

Physical settlement means a short stock future held to expiry delivers the shares, so the futures are rolled the day
before each monthly expiry E (day index E − 1).

- **Signal at E − 2:** for each share, the annualised gap (F / S − 1) × 365 / days to expiry of the future expiring
  at the next monthly expiry E' (round 10's `contract` and `price`, round 8's EQ closes).
- **Eligible:** a share close and a traded E' future on E − 1, and a share close and a price for that future on
  E' − 1.
- **Holdings:** names held last period stay while they rank in the top B × N of eligible names at E − 2; the rest of
  the N places go to the highest-ranked names not held. Equal rupees in each name.
- **Each period, E − 1 to E' − 1:** each name earns (F / S − 1) at E − 1 minus (F / S − 1) at E' − 1 for the same
  future, plus any ordinary dividend with an ex-date after E − 1 and on or before E' − 1 (round 124's rule, at most
  2% of the price).
- **Costs at 2026 rates:** every held name pays a futures round trip each period (round 10's `side_cost10`: selling
  the new future and later buying it back); a name bought pays round 8's share purchase costs, and a name dropped pays
  round 8's share sale costs, both at E − 1.
- **Judged against the market's own carry:** the book's return net of costs minus the equal-weighted return before
  costs of the same period's trade on every eligible name. No beta is fitted.
- **Grid:** N = 10 or 20; B = 1 (always the top N) or 2 (keep a name while it is in the top 2N). 4 settings.

## Data check (before any fit)

At least 90% of fit periods must have 4N eligible names; otherwise that N is dropped.

## Fit and test

- Fit on periods ending July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than
  half the calendar years up and at most 10% of periods skipped; the best fit Sharpe is frozen.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
