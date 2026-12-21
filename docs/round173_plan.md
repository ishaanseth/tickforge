# Round 173 plan: momentum in a book with equal betas on both sides

Written and committed before this rule was run on any years beyond round 172's fit, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Grundy and Martin (2001) found that momentum's crashes come from the different betas of its winners and losers, and
that hedging that beta away makes momentum far steadier. Round 172 ranked momentum against beta, but its book still
had a fit-year beta of -0.47 and -0.34, because the stocks at the two ends of the ranking can still carry different
betas. This round sizes the two sides instead: each period the long side's weight times its average beta equals the
short side's weight times its average beta, so the book starts each month with no beta. The momentum score is round
172's raw score, before ranking against beta. The idea was chosen after round 172's fit and from nothing in the test
years (round 172 tested nothing). Its fit uses round 172's years, so it says less than a fresh one. It is idea 263.

## The bar (METHOD rule 4)

262 tests so far; round 173 adds 1 idea, so **263 tests**, and the bar is **0.05 / 263 = 0.000190**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 133's split-adjusted share returns, round 5's Nifty closes, and round 10's stock futures, periods and costs. A
signal read at the close of expiry day t uses data up to and including day t and trades at the close of day t + 1
(rule 1).

## The score and betas (fixed now)

- Score: the share's compounded return over share-file days t - 251 to t - 21 (at least 200 of those days with a
  return), as round 172 before its beta step.
- Beta: the slope of the share's daily return on the Nifty's over the last 252 share-file days (at least 200), as
  `betaneutral.slope` computes it, kept between 0.2 and 3.

## The book (fixed now)

Each monthly period, among the stocks with a score, a beta and a futures return for the period (at least 4n), buy
the n highest scores and sell the n lowest. With b_L and b_S the two sides' mean betas, the long side's weight is
2 b_S / (b_L + b_S) and the short side's 2 b_L / (b_L + b_S), equal within each side, so the two weights add to 2
and the long weight times b_L equals the short weight times b_S. Each side pays round 10's cost per rupee on its
weight. Held from the next close to the next expiry. Judged beyond the market with the fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of periods skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
