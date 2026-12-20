# Round 113 plan: implied volatility against its own year

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 107's
cache of daily implied volatility and downloads nothing.

## Where the idea comes from (METHOD rule 3)

When a share's options become dear against their own history, buyers are paying up for protection or for lottery
bets, and work on option-implied information finds that shares whose implied volatility has risen unusually far tend
to earn less afterwards (Ang, Bali and Cakici 2010 on changes; Goyal and Saretto 2009 on implied against realised).
Option traders compare implied volatility with its own past year ("IV rank"). Round 63 (idea 127) used the change in
implied volatility over one month, round 64 (idea 128) implied against realised, round 107 (idea 194) how unsteady it
is; no round has placed today's level within the share's own year. This idea did not come from a result of this
project. It is idea 200.

## The bar (METHOD rule 4)

199 tests so far; round 113 adds 1 idea, so **200 tests**, and the bar is **0.05 / 200 = 0.00025**.

## The score (fixed now)

At each monthly expiry day t, from round 107's daily at-the-money straddle volatility: the fraction of the share's
values on the 250 trading days before day t that are below its value on day t (the share needs a value on day t and at
least 150 values in those 250 days). Buy the lowest scores, sell the highest.

**The book:** round 10's monthly long-short stock-futures book, entry at the close after the expiry, beyond the
market. Grid: 10 or 20 shares a side, 2 settings.

## Data check, fit and test

At least 4 times N scored shares in every fit month, with no more than 10% of months short (else that N is dropped);
fit on monthly stock expiries July 2016 to December 2020 with the usual qualifying rule; a frozen rule runs once on
January 2021 to November 2026 and passes only on rule 4.
