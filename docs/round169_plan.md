# Round 169 plan: the call-put information ratio

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Hilliard, Hilliard and Wu (2025, Review of Quantitative Finance and Accounting, "Do short-lived options reveal
information asymmetry?") weight each short-dated option's open interest by its price and by its risk-neutral
chance of expiring out of the money, sum these over calls and over puts, and rank stocks by the calls' share of the
total (their CPIR). Money held in calls that need a large move to pay off points to informed optimism; in such puts,
to informed pessimism. High-CPIR stocks beat low-CPIR stocks in their US sample. Round 136 used the growth of call
against put open interest over a month (tested, it failed); this round uses the level, weighted by money and by how
far out of the money the options are, as the paper does, which is a different quantity. This idea was not chosen from
a test-year result of this project, so it is idea 259, with a real fit.

## The bar (METHOD rule 4)

258 tests so far; round 169 adds 1 idea, so **259 tests**, and the bar is **0.05 / 259 = 0.000193**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 10's F&O files: on each monthly expiry day, every next-month stock option's strike, close and open interest,
and the matching stock future's price. A signal read at the close of expiry day t trades at the close of day t + 1
(rule 1).

## The score (fixed now)

For each next-month option of the stock with open interest above zero, a close above zero and a Black-76 implied
volatility that round 10's solver can find (strikes 80% to 110% of the future, as round 10 already filters): weight =
open interest x close x Pr(out of the money), where Pr(out of the money) is 1 - N(d2) for a call and N(d2) for a put,
d2 = (ln(F / K) - sigma^2 T / 2) / (sigma sqrt(T)) with the option's own implied volatility. CPIR = the calls' sum
over the calls' and puts' sum (at least one of each). Higher is bought.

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
