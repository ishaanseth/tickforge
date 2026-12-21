# Round 157 plan: late-day price pressure

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

NSE's official closing price for a share is the volume-weighted average price of its last 30 minutes of trading,
while the last traded price is the final trade at 3:30. When buyers keep pushing a share up in the closing minutes,
its last price ends above the official close. Carhart, Kaniel, Musto and Reed (2002, Journal of Finance, "Leaning
for the Tape") found that buying pressure at the close, which inflates closing prices, reverses afterwards; Comerton-
Forde and Putnins (2011) found the same for closing-price manipulation. This round expects shares whose last price
kept ending above the official close over the past month to do worse, and those whose last price kept ending below
it to do better. Round 149 used the day's high and low; no round has used the last traded price. This idea was not
chosen from a test-year result of this project, so it is idea 247, with a real fit.

## The bar (METHOD rule 4)

246 tests so far; round 157 adds 1 idea, so **247 tests**, and the bar is **0.05 / 247 = 0.000202**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

NSE share files (EQ series, 2014 on), each day's last traded price and official close per stock-futures symbol. A
signal read at the close of expiry day t uses share-file days up to and including t and trades at the close of day
t + 1 (rule 1).

## The score (fixed now)

For each share-file day with last price P and close C both positive, p = ln(P / C). The score is minus the mean of p
over the last 21 share-file days ending at t, with at least 15 valid days. Higher is bought: the shares whose last
trades sat furthest below the official close are bought, those furthest above are sold.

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
