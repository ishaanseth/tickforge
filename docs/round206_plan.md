# Round 206 plan: timing the Nifty with the number of new listings

Written and committed before this rule was run on any years, under [`METHOD.md`](METHOD.md). Amended before any run:
the first file with ISINs is 22 June 2011, so with a year to learn, six-month sums and 20 months of history, readings
start in mid-2014, and the fit starts in January 2015, not 2014. A second amendment, also before any return was
computed: a count of the listings showed single days with 87 and 125 "new" shares in 2026 (and 15 in August 2019),
far beyond any day of real listings, which look like mass changes of symbols and ISINs in the files; a day with more
than 10 new listings now counts as zero, and only company shares (ISINs starting INE) are counted, not funds.

## Where the idea comes from (METHOD rule 3)

Round 205 timed the Nifty with foreign buying in the primary market and found the sign the issuance papers predict
(heavy issuance, lower returns after; Baker and Wurgler 2000) with a fit t of 1.80, short of 2. The number of new
listings is the issuance measure Baker and Wurgler use themselves (NIPO in their 2006 sentiment index), and NSE's own
daily share files show it directly: a share appearing in the EQ series for the first time under a symbol and an ISIN
never seen before. It was chosen after round 205's fit result, not from any test year, so it is idea 296, with a real
fit.

## The bar (METHOD rule 4)

295 tests so far; round 206 adds 1 idea, so **296 tests**, and the bar is **0.05 / 296 = 0.000169**, with the
bootstrap and 1.5-times-costs checks.

## The reading

From NSE's daily share files in `data/nsecm/cm/` (EQ series), from the first file with ISINs (22 June 2011): a **new listing**
on day d is a row whose symbol and ISIN have both never appeared in an earlier file (so a renamed share, with its old
ISIN, and a share whose ISIN changed after a split, with its old symbol, are not counted). Files from the first year
with ISINs (to 21 June 2012) are used only to learn what was already listed. Each month's count of new listings; the reading at a
month's last share-file day is the sum over the last 6 months. **Heavy** when above the median of the previous 24
monthly readings (at least 20), **light** otherwise. Read at the month's last share-file day, traded at the next
close (rule 1).

## The book

Long the Nifty future while light; while heavy, flat or short (round 175's daily Nifty futures book with round 138's
roll costs), judged beyond the market with the fit-year beta, frozen. **Grid:** heavy = flat or short. 2 settings.

## Data check, fit and test

At least 90% of fit months must have a reading, or the round stops. Fit on January 2015 to December 2020; a setting
qualifies with a Newey-West t of at least 2, more than half the calendar years up and at most 10% of months without a
reading; the best fit Sharpe is frozen with its beta. The frozen rule runs once on January 2021 to November 2026 and
passes only on rule 4.
