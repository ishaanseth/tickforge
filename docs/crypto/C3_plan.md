# Crypto round C3 plan: volatility-managed Bitcoin, Bitcoin-Ether rotation, weekdays only

Written and committed before running anything (Ether's daily closes were downloaded, not looked at beyond their first
and last dates: 9 November 2017 to today). Same method as C1 and C2 ([`METHOD.md`](METHOD.md)): Yahoo daily closes
(UTC days), long or cash, positions change at a close, 0.3% a side on every change in weight, one test on January 2021
to November 2026.

Rule 3: none of these uses a moving-average or momentum filter on one coin's own price, which C1 tested on the test
years. Idea 12 uses C2's fit years only (weekends lost there), not its test.

## The three ideas (crypto ideas 10 to 12)

10. **Volatility-managed Bitcoin** (Moreira and Muir, 2017): hold Bitcoin with weight min(1, 60% / its annualised
    volatility over the last 30 days), the rest in cash. Weights are set from closes up to day t and traded at the close
    of t + 1, and rebalanced only when the weight moves by more than 0.1. Fit 2015 to 2020.
11. **Bitcoin-Ether rotation:** at each week's last close (Sunday), hold for the next week whichever of Bitcoin and Ether
    rose more over the last 30 days, traded at Monday's close. Fit 2018 to 2020 only (Ether's prices start in
    November 2017), so it needs a strong fit to qualify.
12. **Weekdays only:** hold Bitcoin from Sunday's close to Friday's close, cash over Saturday and Sunday.

## The bar

12 crypto ideas so far, so the bar is **0.05 / 12 = 0.0042**, with the 6-month block bootstrap and the 1.5-times-costs
check. Qualify on the fit with a Newey-West t of at least 2 and more than half the calendar years up. Buy-and-hold
Bitcoin and the Indian-tax figures are reported beside as descriptions (for idea 11 the tax is figured on each coin's
own round trips; for idea 10 on the whole Bitcoin holding at each full exit, with partial sales taxed on their share
of the gain).
