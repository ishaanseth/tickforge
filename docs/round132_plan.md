# Round 132 plan: rising against falling average trade size

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Small trades are mostly retail. Barber, Odean and Zhu (2009, "Do retail trades move markets?") found that heavy
small-trade buying is followed by lower returns; Han and Kumar (2013) found that shares dominated by retail trading
earn less; and Barber, Huang, Odean and Schwarz (2022) found that shares swarmed by Robinhood users fall afterwards.
India's retail share of cash-market trading rose sharply after 2016. When a share's average trade size falls well
below its own past (many more small tickets), retail interest has grown; when it rises, larger traders have come in.
No round has used the number of trades in NSE's share files. This idea is my own reading of that work, not chosen from
a test-year result of this project, so it is idea 222, with a real fit.

## The bar (METHOD rule 4)

221 tests so far; round 132 adds 1 idea, so **222 tests**, and the bar is **0.05 / 222 = 0.000225**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- NSE's daily share files already in `data/nsecm/cm/`, EQ series: rupees traded and number of trades (TOTTRDVAL and
  TOTALTRADES, or TtlTrfVal and TtlNbOfTxsExctd in the newer format). Shares are matched to stock futures by symbol.
- A signal read at the close of expiry day t uses share files up to and including day t and trades at the close of
  day t + 1 (rule 1). The look-back comes from the share files, which start well before the F&O files.

## The score (fixed now)

For each stock-futures stock at expiry day t: average trade size over a window = rupees traded / number of trades,
both summed over the window's days with at least one trade. Score = log(average trade size over the last 20 share-file
days) - log(average trade size over the 240 share-file days before them). At least 15 and 180 days with trades are
needed. Higher (trade size rising) is bought.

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
