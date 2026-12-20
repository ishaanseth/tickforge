# Round 117 plan: news network degree

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 104's
GDELT co-mention counts and round 10's cache, and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Hu and Härdle (arXiv 2108.05721, "Networks of News and the Cross-Sectional Returns") linked S&P 500 firms named in the
same news articles and found that a firm's degree in the past month's news network, the number of distinct firms it
was linked to, predicts its next month's return: the highest-degree fifth beat the lowest by about 0.5% a month, after
dropping firms with no links. Round 104 (idea 191) used the same kind of links to carry linked shares' returns over and
found nothing; it did not use how many links a share has. This idea came from an arXiv paper, at the user's request,
and not from a result of this project. It is idea 204.

## The bar (METHOD rule 4)

203 tests so far; round 117 adds 1 idea, so **204 tests**, and the bar is **0.05 / 204 = 0.000245**.

## The score (fixed now)

At each monthly expiry day t: from round 104's pairs (the articles naming both companies in each UTC calendar month,
pairs that share a name dropped as in round 104), the number of distinct other shares linked to the share by at least
one article in the last whole calendar month before the month of day t. Shares with no link are not scored. Buy the
highest degrees and sell the lowest; ties at the same degree are ranked by the total articles in those links (more
ranks higher).

**The book:** round 10's monthly long-short stock-futures book, entry at the close after the expiry, beyond the
market. Grid: 10 or 20 shares a side, 2 settings.

## Data check, fit and test

At least 4 times N scored shares in every fit month, with no more than 10% of months short (else that N is dropped);
fit on monthly stock expiries July 2016 to December 2020 with the usual qualifying rule; a frozen rule runs once on
January 2021 to November 2026 and passes only on rule 4.
