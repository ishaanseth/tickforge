# Round 191 plan: fading only extreme weeks of foreign investors' daily flows

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 183 found on its fit years (2011 to 2020) that the Nifty tended to go against foreign investors' recent daily
net purchases, and round 190 that the effect is gone within a month. Faded every 5 days, round 183's book would have
earned about 7.7% a year before costs but paid about 2.3% in trading. If the reversal comes mostly after unusually
heavy buying or selling, trading only those weeks keeps most of the gain and cuts the costs. This idea was chosen from
rounds 183 and 190's fit results, not from any test year, so it is idea 281, with a real fit.

## The bar (METHOD rule 4)

280 tests so far; round 191 adds 1 idea, so **281 tests**, and the bar is **0.05 / 281 = 0.000178**, with the
bootstrap and 1.5-times-costs checks.

## The rule

Round 183's reading (the sum of the last 5 usable daily net equity flows, each used from the close of the next
reporting day), read every 5 trading days. Against the previous 250 such sums (at least 200): **short** the Nifty
future when the reading is above their q-th percentile, **long** when below their (100 − q)-th, **flat** otherwise,
until the next reading, traded at the next close (rule 1). Round 183's book and costs, judged beyond the market with
the fit-year beta, frozen.

**Grid:** q = 80 or 90. 2 settings.

## Data check, fit and test

Round 183's data check (passed) and pages. Fit on January 2011 to December 2020; a setting qualifies with a
Newey-West t of at least 2, more than half the calendar years up and at most 10% of months without a reading in
force; the best fit Sharpe is frozen with its beta. The frozen rule runs once on January 2021 to November 2026 and
passes only on rule 4.
