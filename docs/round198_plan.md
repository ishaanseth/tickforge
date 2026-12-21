# Round 198 plan: timing the Nifty with market breadth

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Market technicians have long read breadth, the share of stocks that rise, as a sign of how widely a move is shared:
a rise carried by most shares is held to last, one carried by a few large ones to fade (Zweig 1986; Zakon and
Pennypacker 1968 on the advance-decline line). In India the Nifty is 50 large shares, while NSE lists well over a
thousand that trade each day. No round has used breadth; rounds 175 to 178 and 189 timed the Nifty with other
market-wide readings of all NSE shares (delivery share, turnover, skewness, variance, locked upper closes). This idea
was not chosen from a test-year result of this project, so it is idea 288, with a real fit.

## The bar (METHOD rule 4)

287 tests so far; round 198 adds 1 idea, so **288 tests**, and the bar is **0.05 / 288 = 0.000174**, with the
bootstrap and 1.5-times-costs checks.

## The reading

Each calendar month, from round 185's cache of NSE's daily share files (EQ series), over share-days whose share traded
at least Rs 50 lakh that day: the number with a positive return less the number with a negative one, divided by their
sum. Read at the month's last share-file day and traded at the next close (rule 1). The month is **broad** when its
reading is above the median of the previous 24 months (at least 20 of them) and **narrow** otherwise.

## The book

Long the Nifty future while broad; while narrow, flat or short (round 175's daily Nifty futures book with round 138's
roll costs), judged beyond the market with the fit-year beta, frozen. **Grid:** narrow = flat or short. 2 settings.

## Data check, fit and test

At least 90% of fit months must have a reading (at least 10,000 counted share-days), or the round stops. Fit on
January 2010 to December 2020; a setting qualifies with a Newey-West t of at least 2, more than half the calendar
years up and at most 10% of months without a reading; the best fit Sharpe is frozen with its beta. The frozen rule
runs once on January 2021 to November 2026 and passes only on rule 4.
