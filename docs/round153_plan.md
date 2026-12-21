# Round 153 plan: timing the Nifty with the 52-week and record highs

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Li and Yu (2012, Journal of Financial Economics, "Investor attention, psychological anchors, and stock return
predictability") found that the US market's nearness to its 52-week high predicts higher future market returns,
while its nearness to its record high predicts lower ones: investors underreact to news when the index is near the
52-week anchor and overreact when it breaks to new records. Round 66 used the 52-week high for single stocks; no
round has timed the index with these two anchors. This idea was not chosen from a test-year result of this project,
so it is idea 243, with a real fit.

## The bar (METHOD rule 4)

242 tests so far; round 153 adds 1 idea, so **243 tests**, and the bar is **0.05 / 243 = 0.000206**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 5's daily Sensex closes from Yahoo Finance (July 1997 on, a longer record than the Nifty's on Yahoo, which
starts in 2007; the two indexes peak together) and round 138's daily Nifty futures book with roll costs. The reading
is taken at the last Nifty trading day of each calendar month from Sensex closes up to that day, and traded at the
next close (rule 1).

## The signal (fixed now)

x52 = the Sensex close over its highest close in the last 252 trading days; xmax = the close over its highest close
since July 1997. Score = x52 - xmax, which is high when the index is near its 52-week high but well below its
record. **Up** when the score is above the median of all earlier months' scores (at least 24 of them), **down** when
at or below.

## The book (fixed now)

Long the Nifty future while up; when down, flat or short. Judged beyond the market with the fit-year beta, frozen.

**Grid:** down means flat, or short. 2 settings.

## Data check (before any fit)

At least 90% of fit months must have a reading, or the round stops.

## Fit and test

- Fit on January 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of months without a reading; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
