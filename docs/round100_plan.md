# Round 100 plan: selling options on shares in the news

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It uses round 96's
Wikipedia page views (2016 to 2020 downloaded); the 2021 to 2026 views are pulled only if a setting qualifies.

## Where the idea comes from (METHOD rule 3)

Individual investors buy options when they are excited about a share, and their demand pushes option prices above
what the share's later moves justify (Lemmon and Ni 2014; Bollen and Whaley 2004 on demand pressure). Indian retail
traders are among the world's heaviest buyers of options. Round 12 sold delta-hedged at-the-money straddles on Indian
stocks and found a premium before costs, but none of its rules qualified after costs; it chose stocks by liquidity or
by implied volatility. This round chooses them by retail attention: the shares whose Wikipedia page views jumped most
in the week before the expiry, where demand for their options should be strongest. Neither the choice nor the side
came from a result of this project (round 96 tested the shares, not their options). It is idea 187.

## The bar (METHOD rule 4)

186 tests so far; round 100 adds 1 idea, so **187 tests**, and the bar is **0.05 / 187 = 0.000267**.

## The rule (fixed now)

At each monthly stock expiry day t, rank round 12's universe by round 96's attention shock (the last 7 whole UTC days
of page views before day t against the median of the 56 before; baseline at least 5 views a day). Sell round 12's
delta-hedged at-the-money straddle on each of the k shares with the biggest shocks that have one, at the close of
day t + 1, hedged daily with the share's future and closed at the close of the day before the next expiry, with
round 12's costs. Equal weight; returns beyond the market as round 12 measures them. Grid: k = 10 or 20.

## Data check, fit and test

A month counts only if at least half of k straddles can be traded; at most 10% of fit months may be skipped. Fit on
monthly stock expiries July 2016 to December 2020; a setting qualifies with a Newey-West t of at least 2 and more
than half the years up; the best Sharpe is frozen with its beta. A frozen rule runs once on January 2021 to November
2026, after the 2021 to 2026 page views are pulled with the same query, and passes only on rule 4.
