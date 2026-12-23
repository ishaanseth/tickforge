# Round 273 plan: retail lottery demand in stock options as a weekly Nifty tilt

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). It reads the F&O
bhavcopies already on disk (`data/nsefo`, gaps from `data/nseopt`) and round 5's Nifty data, and downloads nothing.

## Where the idea comes from (METHOD rule 3)

Retail traders buy cheap, far out-of-the-money calls as lottery tickets. Bryzgalova, Pavlova and Sikorskaya (2023,
"Retail trading in options and the rise of the big three wholesalers") find that such retail option buying marks
overpricing, and SEBI's 2023 and 2024 studies of individual F&O traders in India show that this trading surges in
exuberant markets. A market-wide surge in lottery demand is then a sentiment gauge, read contrarian (crowd euphoric,
fade it) or as momentum (follow it). The idea is listed as a long shot in [`IDEA_METHODS.md`](IDEA_METHODS.md),
written before any look. Round 112 (idea 199) used out-of-the-money call trading share by share, as a cross-section
of stock futures, and failed its own test; this round is market-wide, a time series, and trades only the Nifty. It
was not shaped by any test-year result of this project. It is **India idea 378**.

## The bar (METHOD rule 4)

**0.05 / 378 = 0.000132**, with the 6-month block bootstrap and the 1.5-times-costs check.

## The measure (fixed now)

From every F&O bhavcopy of a week (ISO week, Monday to Sunday), using only stock options (`OPTSTK` in the old format,
`STO` in the new one), all expiries and strikes, rows with contracts traded above 0 and a positive close:

- **Underlying:** the close of the share's nearest-expiry stock future (`FUTSTK` / `STF`) in the same file. Option
  rows of shares without one that day are left out of both sums.
- **Premium turnover of a row:** the bhavcopy's traded value (`VAL_INLAKH` × 1e5, or `TtlTrfVal`) is notional,
  (strike + premium) × shares traded, so premium turnover = traded value × close / (strike + close), which is
  contracts × lot × close.
- **Lottery call:** a call with strike more than 10% above the underlying (strike > 1.10 × underlying) and close
  below 1% of the underlying.
- **Weekly share:** lottery-call premium turnover summed over the week's files, over all stock-option premium
  turnover summed over the same files. A week's share is computable when at least 3 of its trading days (all of
  them, if it has fewer than 3) have a file.
- **z-score:** (this week's share − mean) / sd (ddof 1) over the computable shares of the previous 52 weeks, not
  counting this week; it needs at least 26 of them, else there is no reading.

## The trade (fixed now, METHOD rule 1)

The signal is read at the close of the week's last trading day t (Friday, or earlier if shut), from files published
by that close. The position is set at the close of day t + 1 (the next trading day) and held until the close of the
trading day after the next signal day. Position: **contrarian** short one Nifty future if z > 1, long if z < −1,
else flat; **follow** the reverse. A week with no reading is flat. Round 5's daily Nifty futures book
(`r5common.close_to_close`): each change in position pays round 5's Nifty buy or sell cost, a long pays (a short
earns) the 5% a year carry, and each monthly roll while in a position pays a round trip, as in round 138.

Months are compounded from daily returns from the first week with a reading on. The book is judged on its own
returns (it is long and short, so not beyond the market); its beta to the Nifty is reported beside.

**Grid:** direction contrarian or follow. 2 settings.

## Data check (before any fit)

The weekly share must be computable on at least 90% of the fit's weeks (July 2016 to December 2020), or the round
stops. The share of weeks with z > 1 and z < −1 is reported.

## Fit and test

- Fit on July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2 and more than half the
  calendar years up; among qualifying settings the best Sharpe is frozen. Before costs: a description only.
- The frozen setting runs once on January 2021 to November 2026 and passes only on rule 4. Twice the costs, the two
  halves of the test, the long and short sides and the beta are reported.
