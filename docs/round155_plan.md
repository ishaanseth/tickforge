# Round 155 plan: liquidity risk

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Acharya and Pedersen (2005, Journal of Financial Economics, "Asset pricing with liquidity risk") and Pastor and
Stambaugh (2003) found that stocks whose returns fall when the whole market becomes less liquid carry a risk that
investors are paid to bear: they earn more than stocks that hold up when liquidity dries up. Round 30 tested how
illiquid a share is itself; no round has measured a share's exposure to swings in the market's liquidity. This idea
was not chosen from a test-year result of this project, so it is idea 245, with a real fit.

## The bar (METHOD rule 4)

244 tests so far; round 155 adds 1 idea, so **245 tests**, and the bar is **0.05 / 245 = 0.000204**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 133's split-adjusted share returns matched to stock-futures symbols, round 132's rupees traded (NSE share
files, 2014 on) and round 5's Nifty closes. A signal read at the close of expiry day t uses data up to and including
day t and trades at the close of day t + 1 (rule 1).

## The score (fixed now)

- Each share-file day, each stock-futures share's Amihud ratio is |return| over rupees traded in crore, for shares
  with both; the market's illiquidity that day is the median of these ratios (at least 50 shares). Its innovation u is
  the day's change in the log of that median.
- On the last 252 share-file days ending at t, regress the share's daily return on the Nifty's daily return and u,
  with a constant, by least squares, using days with all three (at least 200).
- The score is minus the coefficient on u, so the shares that fall most when the market turns illiquid are bought
  and those that hold up best are sold.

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
