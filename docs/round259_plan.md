# Round 259 plan: "open equals high" and "open equals low" on stock futures

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md) and
[`NEW_SEARCH.md`](NEW_SEARCH.md). It uses round 250's share panel, round 252's futures returns and universe and
round 5's Nifty data, and downloads nothing.

## Where the idea comes from (METHOD rule 3)

"Open = High, Open = Low" is among the most shared Indian retail setups: a share that opens at its high for the day
has sellers in control and should keep falling; one that opens at its low should keep rising. Influencers trade it
within the day, which these files cannot test. This round takes the daily version: the whole day's bar, read at the
close, and the trade at the next close, so the open is only part of the signal and never a fill. Round 239 tried
closes below the day's midpoint (idea 239), not the open's place in the range. Nothing here was chosen from any
test-year result. This is **idea 356**, with a real fit.

## The bar (METHOD rule 4)

355 tests so far; round 259 adds 1 idea, so **356 tests**, and the bar is **0.05 / 356 = 0.000140**, with the 6-month
block bootstrap and the 1.5-times-costs check.

## Signal and book

- On day t a share with a stock future (round 252's universe) is an "open = high" day if its open is within 0.05% of
  its high and it closed at least 1% below its open, and an "open = low" day if its open is within 0.05% of its low
  and it closed at least 1% above its open.
- At the close of day t + 1, sell the future of each "open = high" share and buy the future of each "open = low"
  share, and hold for H file days (round 257's book: positions chosen at a close are taken at the next close, capital
  split equally among open positions, half of round 251's 0.131% round trip on each opening and closing). Where
  signals overlap, a share's position is the sign of its signals' sum.
- Judged beyond the market with beta estimated on the fit months and frozen (round 257's way).

**Grid:** H of 1 or 5 days. 2 settings, one idea.

## Data check (before any fit)

At least 90% of fit-year months have at least 20 signals.

## Fit and test

- Fit on July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2 beyond the market and more
  than half the calendar years up; the best qualifying Sharpe ratio is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen setting runs once on January 2021 to November 2026 and passes only on rule 4.
