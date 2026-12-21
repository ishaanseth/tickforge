# Round 184 plan: buying the year's biggest losers after India's tax year ends

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Investors sell losing shares before their tax year ends to book losses against gains, and the selling pressure
lifts once the new year starts: in the US the year's losers rebound in January (Reinganum 1983; Roll 1983), and in
countries whose tax year ends elsewhere the rebound moves with it (Brown, Keim, Kleidon and Marsh 1983 for
Australia's July year). India's tax year ends on 31 March, and short-term losses on listed shares can be set
against short-term gains. Rounds 17 and 69 looked at same-month seasonality in each share's own past, and round 54
at dividend months; no round has bought the tax year's losers at its end. This idea was not chosen from a test-year
result of this project, so it is idea 274, with a real fit.

## The bar (METHOD rule 4)

273 tests so far; round 184 adds 1 idea, so **274 tests**, and the bar is **0.05 / 274 = 0.000182**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 8's panel of NSE share files and its universe: the 200 most traded eligible shares at each month end, with
round 8's share and futures costs. The score is read at the close of the last trading day of March (day t) and the
shares are bought at the close of day t + 1 (rule 1), against a short in the Nifty future of the same value, held
with weights drifting until the close of the last trading day of April, then sold. The book is flat in every other
month, which counts as a zero month.

## The signal (fixed now)

Each eligible share's return over the tax year, from the close of the last trading day of March a year earlier to
day t, from round 8's adjusted price index, for shares with a close on at least 200 of those days. Buy the N lowest.

**Grid:** N = 20 or 40. 2 settings. At least 2N scored shares are needed in a year.

## Data check (before any fit)

At least 80 scored shares at the end of every fit-year March, or the round stops.

## Fit and test

- Fit on 2010 to 2020 (eleven Aprils), monthly returns beyond the market with the fit-year beta. A setting
  qualifies with a Newey-West t of at least 2 and more than half the calendar years up; the best fit Sharpe is
  frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 (six Aprils) and passes only on rule 4. Six events
  can hardly clear this bar; the round counts as a test either way.
