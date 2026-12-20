# Round 121 plan: buying stock futures after a large one-month fall

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 10's
cache and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Parthasarathy and Sendilvelu (2022, "On stock return patterns following large monthly price movements: empirical
evidence from India", Economic Thought journal) studied Nifty 50 shares from 2000 to 2019 and found that a calendar
month's fall of more than 20% was followed by abnormal gains of about 3% in the next month and about 11.6% over six
months, with no such event in the six months before; rises of 20% reversed far less. Bremer and Sweeney (1991) found
the same after large falls in US shares. Round 49 tested a one-month residual reversal ranked across all shares, round
78 a one- or two-week reversal, and round 99 big moves with and without news; none bought only the rare shares that
fell by a fifth in a month and held them for months. The paper was found while searching for papers at the user's
request, and its sample ends in 2019, before this project's test years. It is idea 210, with a real fit.

## The bar (METHOD rule 4)

209 tests so far; round 121 adds 1 idea, so **210 tests**, and the bar is **0.05 / 210 = 0.000238**, with the
bootstrap and 1.5-times-costs checks.

## The rule (fixed now)

- **Event:** at a monthly expiry, a share whose stock future lost 20% or more over the period that just ended (round
  10's return from the day after the last expiry to this expiry, with its corporate-action checks), and that had no
  such event in the 6 periods before. Known at the expiry's close.
- **The book:** round 83's event book on round 10's context. At each expiry, the shares with an event in any of the
  last H periods (this one included) are bought in equal rupees from the next close to the next expiry, with round 10's
  returns and `side_cost10` once per period (stock futures expire monthly, so every position is traded each period).
  With fewer than 3 such shares the period is flat. Returns are judged beyond the market, with the beta to the Nifty
  future fitted on the fit years and frozen.
- **Grid:** H = 1, 3 or 6 periods. 3 settings.

## Data check (before any fit)

At least 90% of fit periods must have 3 or more shares for H = 6, or the round stops; H = 1 and H = 3 are fitted only
if they meet the same test.

## Fit and test

- Fit on expiries July 2016 to December 2020. Round 10's context starts in May 2016, so for the first periods the
  look-back for an earlier event covers only the periods that exist (amended before anything was run: the first draft
  left those periods flat, which would have skipped more than 10% of fit months by construction). A setting qualifies with a Newey-West t of at least 2, more than half the calendar
  years up and at most 10% of months skipped; the best qualifying fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
