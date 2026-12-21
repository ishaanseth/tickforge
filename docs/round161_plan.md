# Round 161 plan: drift after the biggest trading day

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Shares keep drifting in the direction of their price reaction to earnings news (Chan, Jegadeesh and Lakonishok 1996;
Brandt, Kishore, Santa-Clara and Venkatachalam 2008, who measure the reaction over the three days around the
announcement). Round 145 dated results from GDELT news and failed its data check because too few shares had dated
results between seasons. Results days are the days a share trades most, so this round dates each share's latest
news event from its own trading instead: the day in the last three months on which it traded most against its usual
level, provided that was at least three times its usual. Drift after news is stronger in smaller, less followed shares
(Hong, Lim and Stein 2000), so the round uses round 8's book of the 200 most traded NSE shares, midcaps included,
which its share files let it fit on eleven years. Round 145 fitted nothing, and no round has dated events from
trading. This idea was not chosen from a test-year result of this project, so it is idea 251, with a real fit.

## The bar (METHOD rule 4)

250 tests so far; round 161 adds 1 idea, so **251 tests**, and the bar is **0.05 / 251 = 0.000199**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 8's panel of split-adjusted NSE share returns, rupees traded and Nifty closes (October 2007 on). The score uses
data to the month-end close; the basket is bought at the next day's close (rule 1), as round 8's book does.

## The score (fixed now)

At month end t, over the last 63 share-file days ending at t:

- each day e's abnormal trading is its rupees traded over the median of the 60 share-file days before e (at least 40
  with trading);
- the event day is the day with the largest abnormal trading, if that is at least 3; e + 1 must be no later than t;
- the score is the sum of the share's return less the Nifty's over days e - 1, e and e + 1 (all three needed).

Shares with no event have no score. Higher is bought.

## The book (fixed now)

Round 8's book, as in round 160: each month end, among the 200 most traded eligible shares, buy the N with the
highest score in equal weights at the next close against a short in Nifty futures of the same value, with round 8's
costs. A month needs at least 2N scored eligible shares, or the book stays as it was. Judged beyond the market with
the fit-year beta, frozen.

**Grid:** N = 20 or 40. 2 settings.

## Data check (before any fit)

At least 90% of fit month ends must have at least 80 scored eligible shares, or the round stops.

## Fit and test

- Fit on January 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
