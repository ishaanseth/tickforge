# Round 95 plan: US Treasury yields as a leading sign for the Nifty

Written and committed before this rule was run on any years, and before the data was downloaded, under
[`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

When US Treasury yields rise, money leaves emerging markets for safer, now better-paying assets, and Indian shares
fell hard in the 2013 "taper tantrum" for that reason. Studies of emerging-market flows (for example Fratzscher 2012)
find US rates among the main drivers. Round 86 tested oil and the dollar; no round has used US yields. It was not
chosen from a result of this project, so it is a new idea (180), with a real fit.

## The bar (METHOD rule 4)

179 tests so far; round 95 adds 1 idea, so **180 tests**, and the bar is **0.05 / 180 = 0.000278**, with the
bootstrap and 1.5-times-costs checks.

## The rule

- **Data:** Yahoo's daily closes of the US 10-year Treasury yield index (`^TNX`) from `query1.finance.yahoo.com`, its
  md5 saved.
- **The reading for Indian day t:** the yield's change over its last 20 closes dated before day t (US markets close
  after India's, so only earlier closes are used). Short the Nifty near future after a rise, long after a fall; read
  every H F&O days and held from the close of day t+1 (rule 1). Round 86's code and round 77's Nifty book, monthly
  returns beyond the buy-and-hold future with beta frozen at fit.
- **Grid:** H = 5 or 20. 2 settings.

## Data check, fit and test

- At least 90% of fit-year F&O days must have a reading.
- Fit on months February 2010 to December 2020 (t of at least 2, more than half the years up, at most 10% of months
  skipped; the best fit Sharpe frozen with its beta), the fit years before costs as a description, then one test on
  January 2021 to November 2026 under rule 4.
