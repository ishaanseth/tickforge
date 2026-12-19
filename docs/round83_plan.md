# Round 83 plan: shares new to the F&O segment

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md), on round 66's data.

## Where the idea comes from (METHOD rule 3)

SEBI and NSE add shares to the futures and options segment a few times a year, usually after they have grown and
become heavily traded. Studies of option listings in the US (Mayhew and Mihov 2004, among others) find that shares
tend to have run up before their options list and do worse afterwards, and in India a new F&O listing brings a wave
of leveraged retail trading. The idea here is that newly listed stock futures are overpriced for their first months
and drift down against the market. No round has studied F&O entry; round 36 studied the F&O ban and rounds 35 and 45
index additions. It was not chosen from a result of this project, so it is a new idea (164) with a real fit.

## The bar (METHOD rule 4)

163 tests so far; round 83 adds 1 idea, so **164 tests**, and the bar is **0.05 / 164 = 0.000305**, with the
bootstrap and 1.5-times-costs checks.

## The rule

- **Entry date:** the first F&O file day on which a symbol has a stock future, from March 2010 on (symbols already
  trading in January and February 2010 are not entrants). Known on that day, so point in time.
- **The book:** at each monthly expiry's close, the entrants whose entry date fell in the previous W months are sold,
  in equal rupees, from the next day's close to the next expiry (round 10's periods, returns and costs, `side_cost10`
  once per period). With fewer than 3 entrants the period is flat. Monthly returns are judged beyond the market, with
  the beta to the Nifty future fitted on the fit years and frozen, so the short side's market exposure is taken out.
- **Grid:** W = 3 or 6 months. 2 settings.

## Data check (before any fit)

At least 90% of fit periods must have 3 or more entrants for W = 6. The W = 3 setting is fitted only if it meets the
same test. If W = 6 fails, the round stops.

## Fit and test

- Fit on expiries July 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
