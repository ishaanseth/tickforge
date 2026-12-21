# Round 151 plan: salience theory

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Cosemans and Frehen (2021, Journal of Financial Economics, "Salience Theory and Stock Prices: Empirical Evidence")
apply Bordalo, Gennaioli and Shleifer's salience theory to stocks: investors overweight the days on which a stock's
return stood out most from the market's. A stock whose standout days were large gains is overvalued and later earns
less; one whose standout days were losses is undervalued and later earns more. Their salience measure, the covariance
between a stock's salience weights and its returns over the past month, predicts lower returns in the US and in
international markets. No round has used it. This idea was not chosen from a test-year result of this project, so
it is idea 241, with a real fit.

## The bar (METHOD rule 4)

240 tests so far; round 151 adds 1 idea, so **241 tests**, and the bar is **0.05 / 241 = 0.000207**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

Round 133's split-adjusted share returns matched to stock-futures symbols (round 8's calendar). The day's market
return is the equal-weighted mean of every matched share's return that day. A signal read at the close of expiry
day t uses data up to and including day t and trades at the close of day t + 1 (rule 1).

## The score (fixed now, the paper's settings)

Over the last 21 share-file days ending at t, using the days on which the share has a return (at least 15):

- salience of day s: sigma_s = |r_s - m_s| / (|r_s| + |m_s| + 0.1), with m_s the day's market return;
- rank the days from most salient (k = 1) down, ties broken by the later day first; weight w_s = 0.7^k / mean of
  0.7^k over the days used;
- ST = the covariance (population form) of w_s and r_s over those days.

The score is minus ST, so the lowest ST are bought and the highest sold.

## The book (fixed now)

Round 10's monthly long-short stock-futures book through `futbook.run`: the n highest scores bought and the n lowest
sold in equal rupees from the next close to the next expiry, with round 10's costs, judged beyond the market with the
fit-year beta, frozen.

**Grid:** n = 10 or 20. 2 settings.

## Data check (before any fit)

The 54 fit periods must have at least 4n scored stocks in at least 90% of periods for n = 10, or the round stops.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half
  the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
