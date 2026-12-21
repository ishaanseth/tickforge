# Round 231 plan: Wikipedia views of Indian companies before Nifty moves

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Moat, Curme, Avakian, Kenett, Stanley and Preis (2013, *Quantifying Wikipedia usage patterns before stock market
moves*, Scientific Reports) found that weeks with more views of the Wikipedia pages of the Dow Jones companies than in
the weeks before tended to come before falls in the Dow, and built a weekly rule on it: sell when views rose, buy when
they fell. Round 96 used the page views of single Indian companies to pick shares; the total over all of them as a
sign for the whole market has not been tested. The idea comes from that paper, not from any test-year result of this
project, so it is idea 321, with a real fit.

## The bar (METHOD rule 4)

320 tests so far; round 231 adds 1 idea, so **321 tests**, and the bar is **0.05 / 321 = 0.000156**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- Round 96's daily English Wikipedia page views (desktop and mobile) of its fixed list of F&O company titles, from
  BigQuery's public copy of Wikimedia's counts (`data/wiki/pageviews_YYYY.tsv`, April 2016 to December 2020).
- Each week's reading is taken at the week's last NSE trading day t: n(t), the views of all those titles summed over
  the 7 UTC days ending the day before t (a UTC day ends at 05:30 IST the next morning, so day t itself is not used;
  rule 2).

## The rule (fixed now)

Moat et al.'s rule on Nifty futures: if n(t) is above the mean of the previous Δt weeks' readings, short the Nifty
future from the close after t to the close after the next reading; otherwise long. Round 138's book with round 5's
futures costs, roll and carry. Judged beyond the Nifty with the fit-year beta, frozen.

**Grid:** Δt = 3 or 6 weeks. 2 settings.

## Data check (before any fit)

At least 90% of fit weeks must have a reading with all 7 days present, or the round stops.

## Fit and test

- Fit on June 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- If a setting qualifies, the same titles' views for 2021 to 2026 are summed into the same weekly readings in BigQuery
  (dry-run and logged first, about $30), and the frozen rule runs once on January 2021 to November 2026, passing only
  on rule 4.

## Cost of the data

Nothing for the fit.
