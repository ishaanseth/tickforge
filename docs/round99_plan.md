# Round 99: big moves with and without news

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It uses round 97's
GDELT news counts, which are already downloaded for 2015 to 2020; the 2021 to 2026 news is pulled only if a setting
qualifies.

## Where the idea comes from (METHOD rule 3)

Chan (2003) finds that US shares with big monthly moves and public news keep drifting the same way, while big moves
with no news reverse: news-driven moves are underreactions, moves without news are overreactions to noise. Round 75
(idea 149) tried this with abnormal futures volume standing in for news, and found nothing; no round has used actual
news, and GDELT now gives a share's news count each day. Neither the idea nor its direction came from a result of
this project. It is idea 186.

## The bar (METHOD rule 4)

185 tests so far; round 99 adds 1 idea, so **186 tests**, and the bar is **0.05 / 186 = 0.000269**.

## The score (fixed now)

At each monthly expiry day t, for each F&O share with a GDELT name (round 97's map):

- **move:** the share's return over the last 20 F&O days ending at day t, less the Nifty futures' return over the
  same days (round 10's share and market returns); at least 15 days with a share return;
- **news:** 1 if the share's GDELT articles over the 30 whole UTC days before day t are above its median 30-day count
  over the 365 days before those (sampled every 30 days), else −1; the share needs at least one article in that year;
- **score = move × news**: buy winners with news and losers without, sell losers with news and winners without.

**The book:** round 10's monthly long-short stock-futures book, entry at the close after the expiry, out at the next
expiry, beyond the market. Grid: 10 or 20 shares a side, 2 settings.

## Data check, fit and test

As in round 97: at least 4 times N scored shares in every fit month, no more than 10% short; fit on monthly stock
expiries July 2016 to December 2020 with the usual qualifying rule; a frozen rule runs once on January 2021 to
November 2026 after the 2021 to 2026 news is pulled with the same query, and passes only on rule 4.
