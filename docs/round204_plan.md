# Round 204 plan: timing the Nifty with foreign investors' daily bond flows

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). Amended before any run:
NSDL splits debt into categories from 2019, and the reading sums them.

## Where the idea comes from (METHOD rule 3)

Foreign money comes into Indian bonds when investors abroad expect the rupee to hold and Indian rates to fall, the
same conditions that favour Indian shares; bond flows are also less tied to the stock market's own recent moves than
equity flows, which round 183 found followed the market up and were faded after. Studies of emerging-market capital
flows find foreign bond inflows track global risk appetite and the local currency (Rey 2013; Koepke 2019, a survey
of capital-flow drivers). NSDL's daily pages, already downloaded for round 183, also report foreign investors' net
investment in debt. No round has used it. This idea was not chosen from a test-year result of this project, so it is
idea 294, with a real fit.

## The bar (METHOD rule 4)

293 tests so far; round 204 adds 1 idea, so **294 tests**, and the bar is **0.05 / 294 = 0.000170**, with the
bootstrap and 1.5-times-costs checks.

## The reading

From round 183's NSDL pages (`data/fpi183/`), each reporting date's FPI net investment in debt: the debt sub-total
(stock exchange plus primary market, rupees crore), summed over the debt categories NSDL shows that day (one before
2019; General Limit, VRR and later FAR after). As in round 183, a date's figure is used only from the close of
the next reporting date. The reading is the sum of the last 20 usable daily figures; **up** when above the median of
the previous 250 such sums (at least 200), **down** otherwise, read every 20 trading days.

## The book

Long the Nifty future while up; while down, flat or short (round 183's book with round 138's roll costs), judged
beyond the market with the fit-year beta, frozen. **Grid:** down = flat or short. 2 settings.

## Data check, fit and test

At least 90% of fit days must have a reading, or the round stops. Fit on January 2011 to December 2020; a setting
qualifies with a Newey-West t of at least 2, more than half the calendar years up and at most 10% of months without a
reading in force; the best fit Sharpe is frozen with its beta. The frozen rule runs once on January 2021 to November
2026 and passes only on rule 4.
