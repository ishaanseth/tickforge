# Round 93 plan: following foreign investors' monthly flows

Written and committed before this rule was run on any years, and before the data was downloaded, under
[`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Foreign portfolio investors are the largest active buyers and sellers of Indian shares, and studies of emerging
markets (Froot, O'Connell and Seasholes 2001; Richards 2005) find their flows persist from month to month and push
prices in the same direction for some time after. NSDL publishes their net investment each month, compiled from
custodians' reports to SEBI. No round has used these flows; round 79 used foreign institutions' index futures
positions, which is a different thing (positions in futures, not money moving into shares). It was not chosen from a
result of this project, so it is a new idea (177), with a real fit.

## The bar (METHOD rule 4)

176 tests so far; round 93 adds 1 idea, so **177 tests**, and the bar is **0.05 / 177 = 0.000282**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- NSDL's monthly net equity investment by FPIs, in rupees crore, from `www.fpi.nsdl.co.in`'s yearly report pages,
  2009 on; the pages' md5s saved, the raw pages kept out of the repo.
- NSDL counts trades up to the previous trading day, so a month's total is complete on its second trading day. The
  reading for month M is used from the close of the third F&O day of month M+1 and traded at the next close (rule 1).
- **The position:** long the Nifty near future while the latest month's net equity flow is "high", short while it is
  not, until the next month's reading. Round 77's Nifty book, monthly returns beyond its buy-and-hold future with beta
  frozen at fit.

## Grid (fixed now)

- "High" means above zero, or above the median of the previous 12 months' flows. 2 settings.

## Data check (before any fit)

Every month from January 2009 to November 2026 must have a figure.

## Fit and test

- Fit on months February 2010 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than
  half the calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta. Before
  costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
