# Round 137 plan: selling new stock-futures entrants

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Miller (1977) argued that when short selling is hard, prices reflect the optimists and run above value; when shorting
becomes possible, they fall. Chang, Cheng and Yu (2007, Journal of Finance) found that Hong Kong shares fell after
they were added to the list of shares that may be sold short, and Sorescu (2000) found that US shares fell after
options were first listed on them from 1981 on. In India, ordinary investors can barely sell shares short overnight;
stock futures are the practical way. A share that newly gets stock futures, usually after a strong rise in its price
and trading, can be sold short for the first time. Selling the futures of new entrants for their first months should
earn the fall. No round has traded the entry of a share into the F&O segment. This idea was not chosen from a
test-year result of this project, so it is idea 227, with a real fit.

## The bar (METHOD rule 4)

226 tests so far; round 137 adds 1 idea, so **227 tests**, and the bar is **0.05 / 227 = 0.000220**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing (rules 1 and 2)

- Round 10's daily stock futures (NSE's F&O files from May 2016). A symbol **enters** on the first F&O day on which it
  has stock futures after none on any of the previous 60 F&O days; nothing can enter before August 2016, since the
  files start in May.
- A renamed share is not an entrant: if the entering symbol's ISIN in that day's share file (`data/nsecm/cm/`) is the
  ISIN that a symbol with stock futures on any of the previous 60 F&O days carried in its own share file on its last
  such day, the entry is dropped.
- A signal read at the close of expiry day t counts entries on days up to and including t and trades at the close of
  day t + 1.

## The book (fixed now)

Round 120's event book on round 10's context, sold: at each monthly expiry, the stock futures of shares that entered
in the last W calendar days are sold in equal rupees from the next close to the next expiry, with round 10's returns
and `side_cost10` once per period; with fewer than 3 such shares the period is flat. Judged beyond the market with
the fit-year beta, frozen.

**Grid:** W = 90 or 180 days. 2 settings.

## Data check (before any fit)

At least 90% of fit periods must have 3 or more such shares for W = 180, or the round stops; W = 90 is fitted only if
it meets the same test.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
