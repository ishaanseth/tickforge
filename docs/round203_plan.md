# Round 203 plan: the quarter's losers among all liquid NSE shares, over the next quarter's first week

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 200 found a bounce in the quarter's biggest losers among the 200 most traded NSE shares over the first five
trading days of the next quarter, before costs (3.6% to 4.6% a year beyond the market on 2010 to 2020, t 2.4 to 2.7),
and round 202 that it is over within a week. Ng and Wang (2004) find the quarter-turn bounce largest among smaller
losers, which institutions sell hardest before reporting. Each event pays the same costs whatever the shares, so a
bigger bounce among smaller liquid shares would keep more after costs. This round widens round 200's universe to
every NSE share trading at least Rs 50 lakh a day. It was chosen from round 200's fit result, not from any test year,
so it is idea 293, with a real fit.

## The bar (METHOD rule 4)

292 tests so far; round 203 adds 1 idea, so **293 tests**, and the bar is **0.05 / 293 = 0.000171**, with the
bootstrap and 1.5-times-costs checks.

## The rule

- **Universe at a quarter's last share-file day t** (March, June, September, December), from round 185's cache of
  NSE's daily share files (EQ series): shares whose median rupees traded over the previous 60 file days is at least
  Rs 50 lakh (at least 40 of them traded), with a return on at least 50 of the file days since the previous quarter's
  last file day.
- **Score:** the share's compounded return over those days. The N lowest are bought at the first close from t + 1 on,
  within 5 file days, at which the share is not locked at its upper price limit (round 185's rule), and sold 5 file
  days later at the first close not locked at its lower limit, against a Nifty futures short of the same value.
- **Book and costs:** round 186's equal-weighted book (zero on days with no position), round 8's share costs and round
  5's Nifty futures costs; monthly sums beyond the market with the fit-year beta, frozen.

**Grid:** N = 20 or 40. 2 settings.

## Data check (before any fit)

At least 200 eligible shares at every fit quarter end, or the round stops.

## Fit and test

- Fit on 2010 to 2020 (44 quarter turns). A setting qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
