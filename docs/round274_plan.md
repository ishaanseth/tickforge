# Round 274 plan: selling stock futures where share lending and its fee both rose (NSE's SLB files)

Written and committed before any return of this idea was computed, under [`METHOD.md`](METHOD.md). The only things
looked at so far are nine of NSE's daily lending files, for their layout and size.

## Where the idea comes from (METHOD rule 3)

Cohen, Diether and Malloy (2007, "Supply and demand shifts in the shorting market", Journal of Finance): when the
quantity of a share out on loan **and** the fee for borrowing it rise together, demand to short it has risen, and its
price then falls. A higher fee alone can be less supply, and a higher quantity alone can be more supply. It is ranked
first for India in [`IDEA_METHODS.md`](IDEA_METHODS.md), and no round has used the data. Nothing seen in 2021 to 2026
shaped it.

**Closest rounds:** 67 (futures carry) and 124 (the dearest futures) used the cost of borrowing already inside
futures prices; 43 and 92 futures trading and open interest against share trading. This is the change in actual
lending.

**Expected strength.** The paper finds about 3% a month, mostly in smaller shares that are hard to borrow. Shares with
futures are large and can be sold through the future, so few traders need to borrow them. The odds are low.

## The bar (METHOD rule 4)

378 tests so far; round 274 adds 1 idea, so **379 tests**, and the bar is **0.05 / 379 = 0.000132**, with the bootstrap
and 1.5-times-costs checks.

## Data

- NSE's daily Securities Lending and Borrowing file (`nsearchives.nseindia.com/archives/slbs/bhavcopy/`, the archive
  the F&O and share files of rounds 8 and 9 come from). It answered a plain request that named itself as this project,
  so it is not one of NSE's refusals. One row per share and return date: quantity lent that day and the total
  fee paid (value), so value / quantity is the fee per share until the return date.
- Round 9's F&O files, round 8's share files and round 10's caches, rebuilt from the same archive.
- Dividend ex-dates from Yahoo, as in rounds 54 and 103.

## The score (fixed now)

At each monthly expiry day t, for each stock with futures, over two windows of file days: **now**, after the previous
expiry up to t, and **before**, the period before that.

- **Quantity:** shares lent per file day in the window, over all return dates.
- **Fee:** total fees paid divided by the sum of quantity × that day's near-future price × days to the return date /
  365: the fee as a yearly share of the price.
- A stock is scored only if it was lent in both windows and Yahoo shows no ex-dividend date in either (lending jumps
  around record dates for reasons that have nothing to do with shorting).
- dq and df are the log changes of quantity and fee. Stocks where both rose get minus the mean of their two ranks,
  where both fell plus the mean of the ranks of the falls (rank 1 the smallest change among the stocks on that
  side, scaled to 0 to 1). Stocks where one rose and the other fell are not scored.

## The book (fixed now)

Round 10's monthly long-short stock-futures book through `futbook.run`: the n highest scores bought (both fell), the n
lowest sold (both rose), equal rupees, from the close of t + 1 to the next expiry, round 10's costs, judged beyond the
market with the fit-year beta, frozen. A month with fewer than n stocks on either side is skipped.

**Grid:** n = 5 or 10. 2 settings.

## What rules it out, before any fit

- **Thin market:** fewer than 40 futures stocks lent in both windows in half or more of the fit months.
- **Carry again:** the average fit-month rank correlation of the score with round 67's futures carry above 0.5 in size.
- A setting is fitted only if at most 10% of the fit months are skipped.

A failed check still counts the idea.

## Fit and test

- Fit on expiries July 2016 to December 2020. A setting qualifies with a Newey-West t of at least 2, more than half the
  calendar years up and at most 10% of months skipped; the best fit Sharpe is frozen with its beta.
- Before costs on the fit years: a description only.
- The frozen rule runs once on January 2021 to November 2026 and passes only on rule 4.
- **Machine check:** this machine rebuilds round 10's caches from fresh downloads of 2016 to 2020 only, so before the
  fit, round 10's saved calendar-spread fit must come out again (each setting's yearly return within one percentage
  point).

## Result (24 December 2026)

- Data check passed: lending files on 99.9% of fit days, a median of 121 futures stocks lent in both windows, 1 month
  of 54 below 40, and a rank correlation of −0.03 with futures carry. Round 10's saved fit came out again to within 0.4
  percentage points. The 10-a-side setting skipped 9 of 54 months, over the limit, so only 5 a side was fitted.
- Fit: **−8.7% a year beyond the market after costs** (−5.1% before), Newey-West t −0.96, 1 of 5 years up. It does not
  qualify, nothing is frozen and **the test years were not run**. Idea 379 fails.
