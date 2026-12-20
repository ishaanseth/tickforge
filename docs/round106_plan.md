# Round 106 plan: selling index straddles over weekends

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 105's
cache of the F&O day files and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Jones and Shemesh (2018, "Option mispricing around nontrading periods") found that US option returns are much lower
over weekends and holidays than over other nights: option prices do not fall enough on Friday for the time that will
pass before Monday, so the seller earns that decay from Friday's close to Monday's open. **This idea was chosen after
round 105**, which found that selling Nifty and Bank Nifty straddles every night earned about 3% a year before costs
and lost after them, because it traded twice a day. Holding only over nights that span non-trading days trades about
a fifth as often. Round 105's fit years are therefore not unseen for this trade; it is counted as a new test, and the
test years 2021 to 2026 have not been looked at for any overnight trade. It is idea 193.

## The bar (METHOD rule 4)

192 tests so far; round 106 adds 1 idea, so **193 tests**, and the bar is **0.05 / 193 = 0.000259**.

## The trade (fixed now)

Round 105's trade exactly (nearest expiry after the day, the strike nearest the near-month future's close, both legs
traded on both days, the Black-76 delta hedged in near-month futures, round 9's option charges and round 5's futures
costs, each night's profit over the future's close, summed by calendar month), but only on nights from a trading day
t to the next trading day t+1 that are 3 or more calendar days apart (weekends and holidays).

Grid: Nifty or Bank Nifty, 2 settings.

## Data check, fit and test

Data check: each index must have a trade on at least 80% of the fit years' qualifying nights. Fit: July 2016 to
December 2020, with round 9's rule (a Newey-West t of at least 2 and more than half the years up). The best qualifying
setting by Sharpe ratio is frozen and runs once on January 2021 to December 2026, and passes only on rule 4 (mean month
above zero, more than half the years up, one-sided p below the bar). Reported with the test: twice the costs, 2021 to
2023 and 2024 on separately.
