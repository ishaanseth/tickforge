# Round 133 plan: the trend factor

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Han, Zhou and Zhu (2016, Journal of Financial Economics, "A trend factor: Any economic gains from using information
over investment horizons?") score each share by its price's moving averages over 3, 5, 10, 20, 50, 100, 200, 400,
600, 800 and 1,000 trading days, each divided by today's price. Each month they regress the month's returns across
shares on those eleven ratios at the start of the month, average the slopes over the past twelve months, and forecast
next month's return with the averaged slopes and today's ratios. Buying the highest forecasts and selling the lowest
earned about 1.6% a month in US shares, and Liu, Zhou and Zhu (2020) found it strong in China too. Momentum and
reversal rounds here used one horizon at a time; no round has combined price trends across horizons this way. This
idea was not chosen from a test-year result of this project, so it is idea 223, with a real fit.

## The bar (METHOD rule 4)

222 tests so far; round 133 adds 1 idea, so **223 tests**, and the bar is **0.05 / 223 = 0.000224**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- Round 8's split-adjusted share returns (from NSE's share files, October 2007 on), matched to stock-futures symbols
  each day as round 10 matches them, chained into a price index per share. The moving averages and the past
  regressions use only these share prices, so their long look-backs start before the F&O files (May 2016); the trades
  use round 10's stock futures only.
- Months are round 8's F&O expiry-to-expiry spans. A signal read at the close of expiry day t uses share prices up to
  and including day t and trades at the close of day t + 1 (rule 1).

## The score (fixed now)

- At each expiry e, for each share with a valid price on at least 900 of the last 1,000 share-file days and on day e:
  A_L = (mean of the price index over the last L days, valid days only) / price index at e, for the eleven L above.
- For each of the 12 earlier expiry spans (e_j to e_j+1, the latest ending at e), an ordinary least-squares
  regression across shares of the span's share return on a constant and the eleven A_L at e_j, using shares with both;
  at least 50 shares are needed for a span to count, and at least 10 of the 12 spans must count.
- Score at e = the sum over L of (average slope on A_L) times A_L at e. Higher is bought.

## The book (fixed now)

Round 10's monthly long-short stock-futures book through `futbook.run`: the n highest scores bought and the n lowest
sold in equal rupees from the next close to the next expiry, with round 10's costs, judged beyond the market with the
fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Data check (before any fit)

The 54 fit periods must have at least 4n scored stocks in at least 90% of periods for n = 10, or the round stops.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
