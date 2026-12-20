# Round 141 plan: selling option-active stock futures in the expiry week

Written and committed before this rule was run on any years beyond round 140's fit, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 140 bought the stock futures with the most option open interest against their futures open interest, and sold
the least, over the 5 trading days up to each monthly expiry. On its fit years, 2016 to 2020, it lost 8.4% to 12.9%
a year before costs (Newey-West t about -2.8) and was down in 4 of 5 years. Hess (1982) found the same direction in
US optioned shares in 1978 to 1981: they fell in the expiration week, more so with heavier option trading, as
positions were unwound. This round takes the reverse rule as a new idea, chosen from round 140's fit result and
Hess's finding, and from nothing in the test years (round 140 tested nothing). Its fit is the same years, so it says
little beyond round 140's; only the test counts. It is idea 231.

## The bar (METHOD rule 4)

230 tests so far; round 141 adds 1 idea, so **231 tests**, and the bar is **0.05 / 231 = 0.000216**, with the
bootstrap and 1.5-times-costs checks.

## Data, timing and score

As round 140 (`scripts/round3/r140.py`), unchanged, except that **lower** option activity is bought: the score is
minus round 140's.

## The book (fixed now)

Round 140's expiry-week book: each month the n stocks with the least option activity bought and the n with the most
sold in equal rupees from the close 5 F&O days before the monthly expiry to the expiry close, with round 10's costs,
judged beyond the market with the fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Fit and test

- Fit on expiries July 2016 to December 2020 (round 140's data check applies). A setting qualifies with a Newey-West t
  of at least 2, more than half the calendar years up and at most 10% of months skipped; the best fit Sharpe is
  frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
