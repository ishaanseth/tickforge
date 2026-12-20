# Round 119 plan: short index strangles in the last three days

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads round 105's
cache of the F&O day files and round 5's index closes, and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Angarkhe (2026, SSRN 7733420, "The Variance Risk Premium in NIFTY Index Options") found that the premium in Nifty
weekly options sits in the wings and that short strangles held to expiry earned positive returns after charges; among
the variants reported, strangles 2% and 3% from the forward opened three trading days before expiry had the
narrowest losses in bad weeks. Retail buying of short-dated out-of-the-money options in India (Agarwal, Ghosh,
Prabhala and Zhao 2025) is the other side. The paper covers 2020 to 2026, which overlaps this project's test years, so
nothing is taken from its numbers: this round fits on 2016 to 2020 under this project's rules and costs. Round 7 sold
strangles from the start of a period (idea 43) and round 51 sold at-the-money straddles on the last day (idea 115);
no round has sold strangles three days before expiry. The paper was found while searching for papers at the user's
request. It is idea 206.

## The bar (METHOD rule 4)

205 tests so far; round 119 adds 1 idea, so **206 tests**, and the bar is **0.05 / 206 = 0.000243**.

## The trade (fixed now)

For each expiry day E of the index's nearest options (round 114's definition), on the trading day three trading days
before E (the third file before E's in the list of day files):

- **Strikes:** with F the near-month future's close that day, the call whose strike is nearest (1 + w) F among calls
  above F, and the put whose strike is nearest (1 − w) F among puts below F, both expiring on E and both traded that
  day with a close above zero.
- **Sell** both at that day's close and hold them to E, where they settle against round 5's index close for E (the
  official settlement is the index's close). No hedge.
- **Costs:** round 9's option charges on the two sold legs (slippage 1% of each premium, at least half an index point;
  fees, GST, brokerage over the lot; STT on the sale); a short option settled at expiry pays nothing more.
- **Return:** each trade's profit in index points after costs, over F, summed by calendar month of E.

Grid: index (Nifty, Bank Nifty) × w (2%, 3%), 4 settings.

## Data check, fit and test

Data check: a trade on at least 80% of the index's fit-year expiry days, else that index is dropped. Fit: July 2016 to
December 2020, round 9's qualifying rule (a Newey-West t of at least 2 and more than half the years up). The best
qualifying setting by Sharpe ratio is frozen and runs once on January 2021 to December 2026, and passes only on rule 4.
Reported with the test: twice the costs, 2021 to 2023 and 2024 on separately, and the worst month.
