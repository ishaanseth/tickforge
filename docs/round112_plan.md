# Round 112 plan: speculative call buying

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 10's
cache and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Retail option traders buy cheap out-of-the-money calls on shares that catch their attention, and that demand
coincides with overpricing of the share: Bryzgalova, Pavlova and Sikorskaya (2023, "Retail trading in options and the
rise of the big three wholesalers") found that heavy retail option buying predicts lower stock returns, and Agarwal,
Ghosh, Prabhala and Zhao (2025) describe Indian retail traders moving to out-of-the-money contracts. Round 81 (ideas
160-161) used option against share trading and put against call trading, round 68 (idea 136) the put-call ratio; no
round has used how much of a share's option trading is in out-of-the-money calls. This idea did not come from a result
of this project. It is idea 199.

## The bar (METHOD rule 4)

198 tests so far; round 112 adds 1 idea, so **199 tests**, and the bar is **0.05 / 199 = 0.000251**.

## The score (fixed now)

At each monthly expiry day t, from round 10's next-expiry stock options that day: the contracts traded in calls with a
strike at least 5% above the share's next-month future, over all contracts traded in the share's options. A share
needs at least 100 contracts traded in its options that day. Buy the lowest scores and sell the highest.

**The book:** round 10's monthly long-short stock-futures book, entry at the close after the expiry, beyond the
market. Grid: 10 or 20 shares a side, 2 settings.

## Data check, fit and test

At least 4 times N scored shares in every fit month, with no more than 10% of months short (else that N is dropped);
fit on monthly stock expiries July 2016 to December 2020 with the usual qualifying rule; a frozen rule runs once on
January 2021 to November 2026 and passes only on rule 4.
