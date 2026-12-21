# Round 228 plan: following foreign investors into sectors, 2016 to 2020

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Round 227's rule failed its data check only because NSDL lists no sector report for much of 2014 and 2015. From
January 2016 NSDL lists every fortnight but two. Round 228 runs round 227's rule unchanged on the fit years where the
reports are complete. It was chosen after round 227's data check, which looked at no returns, so it is a new idea (idea
318) with a real fit, and round 227 still counts as a test.

## The bar (METHOD rule 4)

317 tests so far; round 228 adds 1 idea, so **318 tests**, and the bar is **0.05 / 318 = 0.000157**, with the
bootstrap and 1.5-times-costs checks.

## Data, timing and the book

As in [`round227_plan.md`](round227_plan.md): NSDL's fortnightly sector-wise FPI pages already downloaded for round
227, round 6's eight matched sector indices, each report used only from the first trading day at least 15 calendar
days after its fortnight ended and traded at the next close, round 6's hedged book holding the k sectors with the most
foreign equity net investment over the last F reports as a share of their foreign equity holdings. Judged beyond the
Nifty with the fit-year beta, frozen.

**Grid:** F = 1 or 3 reports, k = 2 or 3 sectors. 4 settings.

## Data check (before any fit)

At least 90% of the fortnights from January 2016 to December 2020 must have a report that parses with all eight
sectors, or the round stops.

## Fit and test

- Fit on January 2016 to December 2020 (the first returns are earned once the first usable report is traded). A
  setting qualifies with a Newey-West t of at least 2 and more than half the calendar years up; the best fit Sharpe
  is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026, with NSDL's pages for December 2020 on downloaded only
  then, and passes only on rule 4.

## Cost of the data

Nothing.
