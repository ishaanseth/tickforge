# Round 118 plan: fading joint news coverage

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 104's
GDELT co-mention counts and round 10's cache, and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Guo, Peng and Tao (arXiv 1703.02715, "Joint News, Attention Spillover, and Stock Returns") found that news naming
several firms at once spreads investors' attention across them, lifting their prices for a while, after which those
stocks reverse. **This idea was chosen after round 117**, which bought the shares with the most links in the past
month's news network (Hu and Härdle's sign) and lost in every fit year with the 20-a-side book (t −2.20 after costs).
This round takes the other side, as the joint-news paper predicts. Round 117's fit years are therefore not unseen for
this score; it is counted as a new test. The test years 2021 to 2026 have not been looked at for it. It is idea 205.

## The bar (METHOD rule 4)

204 tests so far; round 118 adds 1 idea, so **205 tests**, and the bar is **0.05 / 205 = 0.000244**.

## The score (fixed now)

Round 117's degree exactly (distinct other F&O shares named with the share in GDELT articles in the last whole calendar
month, shares with no link not scored, ties ranked by articles), with the sign reversed: buy the lowest degrees and
sell the highest.

**The book:** round 10's monthly long-short stock-futures book, entry at the close after the expiry, beyond the
market. Grid: 10 or 20 shares a side, 2 settings.

## Fit and test

Fit on monthly stock expiries July 2016 to December 2020 with the usual qualifying rule; a frozen rule runs once on
January 2021 to November 2026 and passes only on rule 4 (Newey-West and block bootstrap p below the bar, a positive
mean at 1.5 times the costs).
