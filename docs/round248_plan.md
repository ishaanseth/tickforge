# Round 248 plan: selling stock straddles only outside results months

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 12's
option book on round 10's context and round 144's GDELT results news (through round 225's results days), and
downloads nothing.

## Where the idea comes from (METHOD rule 3)

Gao, Xing and Zhang (2018, *Anticipating uncertainty: straddles around earnings announcements*) found that US stock
straddles bought a few days before earnings announcements earn high returns, because implied volatility rises too
little ahead of the news; Dubinsky, Johannes, Kaeck and Seeger (2019) measured the same earnings jump risk in option
prices. If the results month is where a seller of stock straddles is most often hurt, a seller who stands aside in the
month a company's results are due keeps more of the volatility premium. Round 12 sold hedged straddles on the stocks
with the most option open interest every month (idea 67; on 2016 to 2020, 1.4% and 2.0% a year beyond the market,
t 0.32 and 0.57) and round 225 predicted results months from GDELT news (idea 315); no round has sold straddles only
outside results months. The idea comes from that paper, not from any test-year result, so it is idea 338, with a real
fit.

## The bar (METHOD rule 4)

337 tests so far; round 248 adds 1 idea, so **338 tests**, and the bar is **0.05 / 338 = 0.000148**, with the
6-month block bootstrap and the 1.5-times-costs check.

## Data and timing

- Results days: round 225's, unchanged: per share and calendar quarter, the day with the most GDELT results articles,
  counted with 2 or more articles. A results day d predicts a result at d + L days, with L = 364 (a year on) or 91 (a
  quarter on), both known before the period starts.
- A share is **due** in a period when a predicted result falls after the entry day and on or before the exit day
  (round 225's `due`).

## The book (fixed now)

Round 12's short straddle book, unchanged except for the names: at each period's entry, of round 12's universe (the
100 stocks with the most option open interest on the signal day), drop the shares due that period, and sell round
12's delta-hedged at-the-money straddle on the 50 with the most open interest among the rest, in equal weights, with
round 12's costs and daily hedge, held to the day before expiry. A period with fewer than 25 priced straddles is flat.
Judged beyond the market with the fit-year beta, frozen.

**Grid:** L = 364 or 91 days. 2 settings.

## Data check (before any fit)

At most 10% of fit periods may be flat for a setting, or that setting is dropped; if both are dropped, the round
stops.

## Fit and test

- Fit on expiries April 2017 to December 2020 (round 225's fit window, the first year in which a year-on prediction
  exists). A setting qualifies with a Newey-West t of at least 2, more than half the calendar years up and at most
  10% of periods skipped; the better fit Sharpe is frozen with its beta.
- Described with the fit, not chosen by it: round 12's book on the same window without the exclusion, and the fit
  before costs.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
