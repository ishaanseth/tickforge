# Round 229 plan: three fit-year near misses held together

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Three rules came close to qualifying on their fit years (2009 to 2020) and were never tested, so their test years have
not been looked at: round 213's Nifty timing against emerging markets (t 1.84, flat when India led), round 219's Nifty
skew trade at 3% wings (t 1.75) and round 224's Bank Nifty skew trade at 3% wings (t 1.66). The first is a market-
timing sign and the other two sell option skew, so they may not move together much. Round 62 held four weak edges
together in the same way. The idea is chosen from those rounds' fit-year results, so it counts as a test (idea 319),
and its fit is a check, not evidence; round 226 already showed that the two skew trades move together.

## The bar (METHOD rule 4)

318 tests so far; round 229 adds 1 idea, so **319 tests**, and the bar is **0.05 / 319 = 0.000157**, with the
bootstrap and 1.5-times-costs checks.

## The book (fixed now)

Each month, the three sleeves as those rounds run them (213 with low = flat, 219 and 224 with x = 3%), each judged
beyond its own market with its own fit-year beta, weighted in inverse proportion to its fit-year monthly volatility
beyond the market, the weights summing to 1. A sleeve with no return in a month (a skipped expiry) earns zero that
month. Months are matched by their label (calendar month for round 213, expiry month for 219 and 224). No grid: 1
setting, frozen with its betas and weights.

## Fit and test

- Fit on January 2009 to December 2020. The book qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up.
- Before costs on the fit years: a description only.
- If it qualifies, it runs once on January 2021 to November 2026 with the frozen weights and betas and passes only on
  rule 4.

## Cost of the data

Nothing: the data of rounds 212, 219 and 224.
