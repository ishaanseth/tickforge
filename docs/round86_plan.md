# Round 86 plan: oil and the dollar as leading signs for the Nifty

Written and committed before these rules were run on any years, and before the data was downloaded, under
[`METHOD.md`](METHOD.md).

## Where the ideas come from (METHOD rule 3)

- **168. Oil** (Driesprong, Jacobsen and Maat 2008, *Striking oil: another puzzle?*): rises in the oil price predict
  lower stock returns over the following month across many countries, as markets are slow to price oil's drag. India
  imports most of its oil, so the effect should be at least as strong there.
- **169. The dollar:** a stronger US dollar tightens money for emerging markets, and foreign investors' flows out of
  India follow with a lag. The idea is that a rise in the dollar index predicts lower Nifty returns.

Round 5 tested following the US stock market overnight (idea 30), and round 6 a weak rupee for IT shares (idea 40);
no round has used oil or the dollar index to time the Nifty. Neither was chosen from a result of this project, so
both are new (168 and 169).

## The bar (METHOD rule 4)

167 tests so far; round 86 adds 2 ideas, so **169 tests**, and the bar is **0.05 / 169 = 0.000296**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- Yahoo's daily closes for Brent crude futures (`BZ=F`) and the US dollar index (`DX-Y.NYB`) from
  `query1.finance.yahoo.com`, with their md5s saved.
- US markets close after India's, so the reading for Indian day t uses only closes dated before day t: the change
  over the last L US trading days up to the day before. It sets the position from the close of day t+1 (rule 1).
- **The position:** short the Nifty near future when the change was up, long when it was down; read every H days.
  Round 77's book, monthly returns beyond the buy-and-hold future with beta frozen at fit.
- **Grid:** L = 20 trading days; H = 5 or 20 F&O days, for each idea.

## Data check (before any fit)

At least 90% of fit-year F&O days must have each reading.

## Fit and test

- Fit on months February 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than
  half the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta. Before
  costs on the fit years: a description only.
- Each frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
