# Round 109: selling out-of-the-money stock strangles

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 12's
option cache and round 10's cache, and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Out-of-the-money options are where buyers overpay most: Bondarenko (2014) and Bakshi and Kapadia (2003) found the most
negative returns for options away from the money, and Agarwal, Ghosh, Prabhala and Zhao (2025, "Animal spirits on
steroids") found that Indian retail option buyers move to cheaper out-of-the-money contracts and lose on them. Round 12
(ideas 67-69) sold delta-hedged at-the-money stock straddles, and round 100 (idea 187) the same on shares in the news;
round 7 sold index strangles (idea 43). No round has sold stock options away from the money. This idea did not come
from a result of this project. It is idea 196.

## The bar (METHOD rule 4)

195 tests so far; round 109 adds 1 idea, so **196 tests**, and the bar is **0.05 / 196 = 0.000255**.

## The trade (fixed now)

Round 12's periods, universe, costs and daily delta hedge, with a strangle in place of the straddle:

- **Strikes:** at entry, the call whose strike is above the period future's price and nearest 105% of it, and the put
  whose strike is below it and nearest 95% of it, each traded at entry with a close above zero.
- **Hedge:** each leg's Black-76 delta from its own implied volatility at entry, reset at every close in futures, as
  round 12 hedges its straddles.
- **Exit:** the close of the day before expiry, each leg valued as round 12 values its straddle's legs (its close if
  traded, else its settlement price, else its value against the future).
- **Book:** sell a strangle on each of the k shares with the most option open interest on the signal day (round 12's
  universe), equal weight per rupee of notional, return beyond the market as round 12 measures it.

Grid: k = 20 or 50, 2 settings.

## Fit and test

Round 12's rules: a month needs strangles on at least half of k shares, else it is skipped; fit on July 2016 to
December 2020 with the usual qualifying rule (Newey-West t of at least 2, more than half the years up, at most 10% of
months skipped); a frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
