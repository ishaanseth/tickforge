# Round 205 plan: timing the Nifty with foreign buying of new issues

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Waves of new share issues mark times when investors pay up for equity, and heavy issuance predicts lower market
returns afterwards (Baker and Wurgler 2000, "The equity share in new issues and aggregate stock returns"; Baker and
Wurgler 2006 use IPO volume in their sentiment index). NSDL's daily pages, downloaded for round 183, split foreign
investors' equity purchases into the stock exchanges and "primary market and others": IPOs, follow-on offers and
qualified institutional placements. Heavy foreign buying in the primary market is a measure of issuance that the
market can see each day. No round has used it. This idea was not chosen from a test-year result of this project, so
it is idea 295, with a real fit.

## The bar (METHOD rule 4)

294 tests so far; round 205 adds 1 idea, so **295 tests**, and the bar is **0.05 / 295 = 0.000169**, with the
bootstrap and 1.5-times-costs checks.

## The reading

From round 183's NSDL pages, each reporting date's FPI net equity investment through the primary market and others
(rupees crore), each used from the close of the next reporting date. The reading is the sum of the last 60 usable
daily figures; **heavy** when above the median of the previous 500 such sums (at least 400), **light** otherwise, read
every 20 trading days.

## The book

Long the Nifty future while light; while heavy, flat or short (round 183's book with round 138's roll costs), judged
beyond the market with the fit-year beta, frozen. **Grid:** heavy = flat or short. 2 settings.

## Data check, fit and test

At least 90% of fit days must have a reading, or the round stops. Fit on January 2012 to December 2020 (the reading
needs about two years of history from January 2010); a setting qualifies with a Newey-West t of at least 2, more than
half the calendar years up and at most 10% of months without a reading in force; the best fit Sharpe is frozen with
its beta. The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
