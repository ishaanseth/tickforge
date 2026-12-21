# Round 183 plan: following foreign investors' daily flows into Indian shares

Written and committed before this rule was run on any years, and before the daily data was downloaded, under
[`METHOD.md`](METHOD.md).

## Where the idea comes from (METHOD rule 3)

Foreign portfolio investors' flows into emerging-market shares persist from day to day and push prices the same way
for some time after (Froot, O'Connell and Seasholes 2001; Richards 2005, who finds the price effect of foreign flows
in Asian markets lasts beyond the day they trade). Round 93 used NSDL's monthly totals and read them once a month.
NSDL also publishes the same flows day by day. No round has used the daily figures. This idea was not chosen from a
test-year result of this project, so it is idea 273, with a real fit.

## The bar (METHOD rule 4)

272 tests so far; round 183 adds 1 idea, so **273 tests**, and the bar is **0.05 / 273 = 0.000183**, with the
bootstrap and 1.5-times-costs checks.

## Data and timing

- NSDL's "Daily Trends in FPI Investments" archive at `www.fpi.nsdl.co.in` (a domain the owner allowed), one page per
  month, 2010 on: for each reporting date, FPIs' net equity investment through the stock exchanges, in rupees crore.
  The pages' md5s are saved; the raw pages stay out of the repo.
- NSDL's figure for a reporting date covers trades up to the previous trading day, and the hour it is published is
  not recorded. To be safe, the figure for reporting date D is used only from the close of the next reporting date
  after D, and traded at the close after that (rule 1).
- Round 5's daily Nifty futures book with round 138's roll costs, judged beyond the market with the fit-year beta,
  frozen.

## The signal (fixed now)

The sum of the last 5 usable daily net equity flows. **Up** when it is above the median of the previous 250 such
sums (at least 200 of them), **down** otherwise. Read every H trading days; the position is +1 when up and −1 when
down until the next reading.

**Grid:** H = 1 or 5 days. 2 settings.

## Data check (before any fit)

At least 90% of fit days must have a reading, or the round stops.

## Fit and test

- Fit on January 2011 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of months without a reading; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
