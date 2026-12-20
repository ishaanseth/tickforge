# Round 101 plan: business-group spillovers

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Cohen and Frazzini (2008) find that news about a firm's economic partners reaches its own price slowly: a portfolio
that follows its customers' last-month returns earns a large premium. In India the tightest economic links are the
business groups (Tata, Aditya Birla, Bajaj, Adani and others), whose firms share owners, managers, lenders and
reputations, and group news is often about the group as a whole. Studies of Korean chaebols find group members' past
returns predict each other's. Round 25 (idea 89) used statistical companions, the shares whose returns moved most
alike, not ownership links, and found nothing; no round has used business groups. This idea did not come from a
result of this project. It is idea 188.

## The bar (METHOD rule 4)

187 tests so far; round 101 adds 1 idea, so **188 tests**, and the bar is **0.05 / 188 = 0.000266**.

## The score (fixed now)

Twenty business groups and their F&O symbols are listed in
[`results/round101/groups.json`](../results/round101/groups.json), from public knowledge of who controls each firm;
the four firms that changed hands into a listed group count in it only from the date control passed (ACC and Ambuja to
Adani in September 2022, Mindtree to L&T in July 2019, CG Power to Murugappa in November 2020). At each monthly expiry
day t, a group member's score is the average return of its other group members over the last 20 F&O days ending at
day t (round 10's share returns, each needing at least 15 days), less the Nifty futures' return over those days.
Buy the highest scores and sell the lowest.

**The book:** round 10's monthly long-short stock-futures book, entry at the close after the expiry. The group
universe is small, so the grid is 5 or 10 shares a side, 2 settings.

## Data check, fit and test

At least 4 times N scored shares in every fit month, with no more than 10% of months short (else that N is dropped);
fit on monthly stock expiries July 2016 to December 2020 with the usual qualifying rule; a frozen rule runs once on
January 2021 to November 2026 and passes only on rule 4.
