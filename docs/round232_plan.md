# Round 232 plan: the Nifty in results season

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Savor and Wilson (2016, *Earnings Announcements and Systematic Risk*) found that the US market earns more in the
months when many firms report, because announcing firms carry more market risk then. Round 225 tested the premium for
single shares due to report and found nothing in its fit; this round asks the market-wide question. Indian companies
must report each quarter within 45 days of its end (60 days for the year), so most report in the month after a quarter
ends and the first half of the month after that. The rule is chosen after round 225's fit, which looked at shares, not
the index; it counts as a test (idea 322) with a real fit.

## The bar (METHOD rule 4)

321 tests so far; round 232 adds 1 idea, so **322 tests**, and the bar is **0.05 / 322 = 0.000155**, with the
bootstrap and 1.5-times-costs checks.

## The rule (fixed now)

Round 214's monthly timing book (`r138`), with the month's sign fixed by the calendar, known in advance: the reading at
each month's last NSE trading day is +1 when the next month is January, February, April, May, July, August, October or
November (results season) and −1 when it is March, June, September or December. Long the Nifty future from the next
close while the reading is +1, otherwise flat or short, with round 5's futures costs and carry. Judged beyond the
Nifty with the fit-year beta, frozen.

**Grid:** low = flat or short. 2 settings.

## Fit and test

- Fit on January 2009 to December 2020. A setting qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.

## Cost of the data

Nothing: round 5's Nifty.
