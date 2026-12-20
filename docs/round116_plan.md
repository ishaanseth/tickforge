# Round 116 plan: physical momentum

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 10's and
round 19's caches and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Choi (2014) defined "physical momentum" by treating a share's log return as velocity and the inverse of its turnover
as mass. Sharma, Guhathakurta and Pal (arXiv 2302.13245, "Physical momentum in the Indian stock market") built these
portfolios from NSE 500 shares for 2014 to 2021 and found that the best monthly one, the inverse-turnover-weighted mean
of monthly log returns over six months (their p²(1/υ)), bought winners and sold losers profitably. Plain momentum was
tried in rounds 46, 52 and 66 (ideas 110, 116, 130) and residual momentum in round 71; none weighted past months by
how little the share traded in them. This idea came from an arXiv paper, at the user's request, and not from a result
of this project. It is idea 203.

## The bar (METHOD rule 4)

202 tests so far; round 116 adds 1 idea, so **203 tests**, and the bar is **0.05 / 203 = 0.000246**.

## The score (fixed now)

At each monthly expiry day t, the 126 trading days ending at t are split into 6 blocks of 21. For each block i: v_i is
the log of one plus the share's compounded return over the block (round 10's daily share returns, at least 15 days
with a return), and υ_i is the share's turnover in the block, taken as the rupees traded (round 19's cache) divided by
the share's price level (the compounded returns from the first day of the 126), which is proportional to shares
traded over shares outstanding when the share count is steady. The score is Σ (v_i / υ_i) / Σ (1 / υ_i) over the
blocks, needing all 6 blocks. Buy the highest scores and sell the lowest.

**The book:** round 10's monthly long-short stock-futures book, entry at the close after the expiry, beyond the
market. Grid: 10 or 20 shares a side, 2 settings.

## Data check, fit and test

At least 4 times N scored shares in every fit month, with no more than 10% of months short (else that N is dropped);
fit on monthly stock expiries July 2016 to December 2020 with the usual qualifying rule; a frozen rule runs once on
January 2021 to November 2026 and passes only on rule 4.
