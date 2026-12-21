# Round 207 plan: timing the Nifty with the rupee's last month

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Foreign investors judge Indian shares in dollars, and a firming rupee raises their returns and draws more money in,
which then supports the market; a falling rupee does the reverse (Brooks, Edison, Kumar and Sløk 2004 on exchange
rates and portfolio flows; Hau and Rey 2006 on the link between currency moves and equity flows). Round 6 used a weak
rupee for IT shares only, round 86 the dollar index against all currencies and round 159 each share's exposure to the
rupee. No round has timed the Nifty with the rupee itself. NSDL's daily pages, downloaded for round 183, carry RBI's
reference rate for each reporting date. This idea was not chosen from a test-year result of this project, so it is
idea 297, with a real fit.

## The bar (METHOD rule 4)

296 tests so far; round 207 adds 1 idea, so **297 tests**, and the bar is **0.05 / 297 = 0.000168**, with the
bootstrap and 1.5-times-costs checks.

## The reading

From round 183's NSDL pages, the rupees per dollar NSDL quotes for each reporting date (RBI's reference rate),
used from the close of the next reporting date. At each month's last NSE trading day t, the reading is the rupee's
move over the month: minus the change in rupees per dollar from the latest usable rate a month before to the latest
usable rate at t, so that a firmer rupee reads higher. **Firm** when above the median of the previous 24 monthly
readings (at least 20), **soft** otherwise, traded at the next close (rule 1).

## The book

Long the Nifty future while firm; while soft, flat or short (round 175's daily Nifty futures book with round 138's
roll costs), judged beyond the market with the fit-year beta, frozen. **Grid:** soft = flat or short. 2 settings.

## Data check, fit and test

At least 90% of fit months must have a reading, or the round stops. Fit on January 2012 to December 2020; a setting
qualifies with a Newey-West t of at least 2, more than half the calendar years up and at most 10% of months without a
reading; the best fit Sharpe is frozen with its beta. The frozen rule runs once on January 2021 to November 2026 and
passes only on rule 4.
