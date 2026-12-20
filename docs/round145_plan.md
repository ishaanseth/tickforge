# Round 145 plan: drift after the price reaction to quarterly results

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Brandt, Kishore, Santa-Clara and Venkatachalam (2008) and Chan, Jegadeesh and Lakonishok (1996) found that shares
keep drifting for weeks in the direction of their price reaction to an earnings announcement; in recent US data the
drift after the announcement return is stronger than after the earnings surprise itself. Round 144 used the tone of
results news; round 99 used moves on any news. No round has measured the share's own price reaction in the days
around its results. Round 144's GDELT results news gives each company's results dates. This idea was not chosen from
a test-year result of this project, so it is idea 235, with a real fit.

## The bar (METHOD rule 4)

234 tests so far; round 145 adds 1 idea, so **235 tests**, and the bar is **0.05 / 235 = 0.000213**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- Round 144's GDELT results news (`data/gdelt144/results.tsv`, March 2016 to 2020; the 2021 to 2026 pull only if a
  setting qualifies). A **results date** is a UTC day with results articles for the company and none on the 30
  days before it.
- Round 10's daily share returns and Nifty futures returns on F&O days.
- The **announcement return** for results date D is the share's return less the Nifty futures' return over the F&O
  days from the last F&O day before D (excluded) to the first F&O day after D (included), i.e. the day before, the day
  itself if it is an F&O day, and the day after, compounded; at least 2 of those days need a share return.
- A signal read at the close of expiry day t uses the latest results date D whose window ends on or before day t and
  lies within 60 calendar days of t, and trades at the close of day t + 1 (rule 1).

## The book (fixed now)

Round 10's monthly long-short stock-futures book through `futbook.run`: the n highest announcement returns bought and
the n lowest sold in equal rupees from the next close to the next expiry, with round 10's costs, judged beyond the
market with the fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Data check (before any fit)

The 54 fit periods must have at least 4n scored stocks in at least 90% of periods for n = 10, or the round stops.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
