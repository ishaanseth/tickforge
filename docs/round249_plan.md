# Round 249 plan: selling index straddles across US Federal Reserve announcements

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 105's
cache of the F&O day files and downloads the Fed's meeting pages again with round 33's code, from
`www.federalreserve.gov` (allowed on 18 December), because round 33's copies are no longer on disk.

## Where the idea comes from (METHOD rule 3)

Beber and Brandt (2006) found that implied volatility rises before scheduled US macroeconomic announcements, the
Fed's among them, and falls once they are out. The Fed announces after the Indian close, so Indian index options
carry its decision overnight into the next session. Round 247 sold straddles across the RBI's own announcements and
found the event priced about right (nothing before costs); this round asks the same of the Fed, whose news reaches
India while its market is shut. It was chosen after round 247's fit, not after any test-year result, so under rule 3
it is idea 339, with a real fit. Round 33 held Nifty futures before Fed announcements (idea 97).

## The bar (METHOD rule 4)

338 tests so far; round 249 adds 1 idea, so **339 tests**, and the bar is **0.05 / 339 = 0.000147**, with the
6-month block bootstrap and the 1.5-times-costs check.

## Data and timing

- Announcement days: the last days of the Fed's scheduled meetings, by round 33's parser (calls, notation votes
  and unscheduled meetings left out), from fresh copies of the same pages, with their md5s saved.
- For an announcement on US date D, entry is the close of the last Indian trading day on or before D (the statement
  comes after the Indian close), and exit is the close of the first Indian trading day after D. Both are known in
  advance from the Fed's published schedule.

## The trade (fixed now)

Round 105's straddle and costs, held from one close to a later close instead of to the next open:

- At the entry close, sell the call and the put of the nearest expiry after the entry day at the strike nearest the
  near-month future's close, both traded that day with a close above zero, and buy the future's delta of the
  straddle (Black's formula at the straddle's own implied volatility) as a hedge.
- At the exit close, buy both options back at their closes and close the hedge at the future's close.
- Costs: round 9's option charges on all four option trades and round 5's futures costs on the hedge.
- Return: profit in index points after costs over the entry future's close; each calendar month's return is the sum
  of its announcements' returns, and months with no announcement count as zero.

**Grid:** the index (Nifty, Bank Nifty). 2 settings.

## Data check (before any fit)

For each index, a priced trade on at least 80% of the fit-year announcements, or that index is dropped.

## Fit and test

- Fit on July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up; the better qualifying Sharpe ratio is frozen.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
