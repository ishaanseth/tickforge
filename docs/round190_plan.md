# Round 190 plan: fading foreign investors' daily flows, read once a month or once a quarter

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 183 followed foreign portfolio investors' daily net purchases of Indian shares (NSDL) in the Nifty future and
lost money on its fit years, 2011 to 2020, before costs too (−4.3% and −7.7% a year read every 1 and 5 days): the
market tended to go the other way after heavy foreign buying. Foreign investors in India are known to buy after
rises (Bekaert, Harvey and Lumsdaine 2002 on the feedback trading of foreign flows in emerging markets), so heavy
buying may mark short-term tops. Faded and read every 5 days, round 183's book would have made only about 5% a year
after costs, short of a t of 2, because the trading cost about 2% a year. This round fades the same reading but holds
each position longer. It was chosen from round 183's fit result, not from any test year, so it is idea 280, with a
real fit.

## The bar (METHOD rule 4)

279 tests so far; round 190 adds 1 idea, so **280 tests**, and the bar is **0.05 / 280 = 0.000179**, with the
bootstrap and 1.5-times-costs checks.

## The rule

Round 183's reading exactly (the sum of the last 5 usable daily net equity flows, each used from the close of the next
reporting day; up when above the median of the previous 250 sums, at least 200), with the position turned round:
**short** the Nifty future when up, **long** when down, until the next reading. Round 183's book, costs and judging,
beyond the market with the fit-year beta, frozen.

**Grid:** read every H = 20 or 60 trading days. 2 settings.

## Data check, fit and test

Round 183's data check (passed) and pages. Fit on January 2011 to December 2020; a setting qualifies with a
Newey-West t of at least 2, more than half the calendar years up and at most 10% of months without a reading; the
best fit Sharpe is frozen with its beta. The frozen rule runs once on January 2021 to November 2026 and passes only on
rule 4.
