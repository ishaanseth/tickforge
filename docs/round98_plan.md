# Round 98 plan: fading retail enthusiasm

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Three earlier rounds measured, in different ways, how keen people were on a share over the last few weeks: its
overnight moves, when individual buyers' orders fill (round 28, idea 92), the jump in its Wikipedia page views
(round 96, idea 181) and the rise in the tone of its news (round 97, idea 183). In each, buying the keenest shares lost
money on the 2016 to 2020 fit years and buying the least keen made a little, but no single measure qualified. Barber
and Odean (2008) and Da, Engelberg and Gao (2011) describe the same thing: attention-driven buying pushes prices up
for a short time and the push then reverses. This round averages the three measures into one score and buys the least
keen shares, selling the keenest.

**Honest limit.** The three parts and their direction were chosen after seeing their fit-year results, so the fit
years are not a fair check of this rule; only the test can be. None of the three was ever run on 2021 to 2026 (none
qualified), so no test-year result shaped this idea, and rule 3 allows it a test. It is idea 185.

## The bar (METHOD rule 4)

184 tests so far; round 98 adds 1 idea, so **185 tests**, and the bar is **0.05 / 185 = 0.000270**, with the
bootstrap and 1.5-times-costs checks.

## The score (fixed now)

At each monthly expiry, for each F&O share, each of the three parts is ranked among the shares that have it, as a
percentile from 0 (keenest) to 1 (least keen):

- **overnight:** minus the sum of the share's overnight moves over the last 20 share-file days up to the expiry day
  (round 28's measure; at least 15 days);
- **attention:** minus round 96's attention shock (whole UTC days before the expiry day);
- **tone:** minus round 97's change in news tone (whole UTC days before the expiry day).

The score is the average of the ranks a share has; a share needs at least two of the three. Wikipedia and GDELT data
are matched to shares exactly as in rounds 96 and 97 (the same title and name maps).

**The book:** round 10's monthly long-short stock-futures book, signal at each monthly expiry, entry at the next close,
out at the next expiry, beyond the market as round 10 measures it. Grid: 10 or 20 shares a side, 2 settings.

## Data check, fit and test

As in round 96: at least 4 times N scored shares in every fit month, with no more than 10% of fit months short; fit on
monthly stock expiries July 2016 to December 2020 (a setting qualifies with a Newey-West t of at least 2, more than
half the years up, at most 10% of months skipped; the best fit Sharpe is frozen with its beta). If a setting
qualifies, the 2021 to 2026 page views and news are downloaded with the same queries, and the frozen rule runs once
on January 2021 to November 2026, passing only on rule 4.
