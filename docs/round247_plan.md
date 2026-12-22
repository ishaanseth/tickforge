# Round 247 plan: selling index straddles across RBI policy days

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 105's
cache of the F&O day files and downloads the RBI's yearly policy pages again with round 34's code (from
`www.rbi.org.in`, allowed on 18 December), because round 34's copies are no longer on disk.

## Where the idea comes from (METHOD rule 3)

Beber and Brandt (2006, *The effect of macroeconomic news on beliefs and preferences: evidence from the options
market*) found that index implied volatility rises before scheduled macroeconomic announcements and falls once they
are out, and Dubinsky, Johannes, Kaeck and Seeger (2019) priced the same event premium in options around scheduled
earnings news. If option buyers pay more for a scheduled event than the move it usually brings, selling a straddle
over the announcement earns the difference. The RBI's monetary policy announcements are scheduled and come during
Indian trading hours. Round 34 held Bank Nifty futures before them (idea 98), and rounds 105, 106, 114 and 119 sold
index options at other times; no round has sold options across a scheduled announcement. The idea comes from that
literature, not from any test-year result, so it is idea 337, with a real fit.

## The bar (METHOD rule 4)

336 tests so far; round 247 adds 1 idea, so **337 tests**, and the bar is **0.05 / 337 = 0.000148**, with the
6-month block bootstrap and the 1.5-times-costs check.

## Data and timing

- Announcement days: round 34's list (its parsing and merging rule, unchanged), read from fresh copies of the same
  RBI pages, with their md5s saved.
- For each announcement on day A, entry is the close of the last trading day before A, and exit is the close of the
  first trading day on or after A. Both are known in advance, because the RBI publishes its schedule; the rule uses
  nothing from A itself.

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
