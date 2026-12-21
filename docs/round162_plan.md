# Round 162 plan: buying the biggest falls on heavy trading

Written and committed before this rule was run on any years beyond round 161's fit, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 161 bought, among the 200 most traded NSE shares, those that rose most against the Nifty in the three days
around their heaviest trading day of the last three months. On its fit years, 2010 to 2020, they lagged the market
before costs (13.0% a year with 20 shares, t -2.58) and after costs in 9 of 11 years: heavy-volume jumps reversed.
This round takes the other end as a new idea: buy the shares that fell most against the Nifty around their heaviest
trading day, expecting the same overreaction to reverse upwards. It was chosen from round 161's fit result and from
nothing in the test years (round 161 tested nothing). Round 161 held only the top of the ranking, so this book's fit
is new, but it uses the same years and the same score, so it says less than a fresh one. It is idea 252.

## The bar (METHOD rule 4)

251 tests so far; round 162 adds 1 idea, so **252 tests**, and the bar is **0.05 / 252 = 0.000198**, with the
bootstrap and 1.5-times-costs checks.

## Data, timing and score

As round 161 (`scripts/round3/r161.py`), unchanged, except that the **lowest** event scores are bought: the score is
minus round 161's.

## The book (fixed now)

Round 8's book, as in round 161: each month end, among the 200 most traded eligible shares, buy the N with the
highest (reversed) score in equal weights at the next close against a short in Nifty futures of the same value, with
round 8's costs. A month needs at least 2N scored eligible shares, or the book stays as it was. Judged beyond the
market with the fit-year beta, frozen.

**Grid:** N = 20 or 40. 2 settings.

## Fit and test

- Fit on January 2010 to December 2020 (round 161's data check applies). A setting qualifies with a Newey-West t of at
  least 2 and more than half the calendar years up; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
