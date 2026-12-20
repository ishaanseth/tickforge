# Round 102 plan: the slope of stock option volatility

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

The implied volatility of a share's options usually rises with maturity; when the next month's options are dear
against the month after, traders are paying up for near-term protection or speculation. Vasquez (2017) finds that the
slope of a stock's implied-volatility term structure predicts its option returns, and later work finds it predicts
the shares' own returns too. Round 85 (ideas 166, 167) used the Nifty's term structure to time the index; rounds 63,
64 and 69 used the level and change of stock implied volatility, never the slope between two maturities. The sign for
shares is not settled in the literature, so the side is part of the grid. It is idea 189.

## The bar (METHOD rule 4)

188 tests so far; round 102 adds 1 idea, so **189 tests**, and the bar is **0.05 / 189 = 0.000265**.

## The score (fixed now)

On each monthly expiry day t, after the expiring contracts are gone, each F&O share has a near month (expiring at the
next monthly expiry) and a far month (the one after). For each, the implied volatility of the at-the-money straddle
(the strike nearest that month's future, call and put both traded with a positive close) is solved from day t's
closes, as round 12 does. The score is far minus near. Side: buy the steepest slopes or the most inverted. Grid: side
high or low, 10 or 20 shares a side, 4 settings.

**The book:** round 10's monthly long-short stock-futures book, entry at the close after the expiry (rule 1), beyond
the market.

## Data check, fit and test

At least 4 times N scored shares in every fit month, with no more than 10% of months short (else that N is
dropped); fit on monthly stock expiries July 2016 to December 2020 with the usual qualifying rule; a frozen rule runs
once on January 2021 to November 2026 and passes only on rule 4.
