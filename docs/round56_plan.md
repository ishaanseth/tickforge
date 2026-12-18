# Round 56 plan: switching among Indian ETFs and gold by their past returns

Written and committed before any ETF price was downloaded or any rule was run. Rounds 5 and 6 timed the Nifty alone by its own trend (ideas 25 and 26) and rotated among sector indices (idea 34); none passed. This round adds what those lacked, an asset that tends to rise when Indian shares fall: gold. Each month it holds the one or two of four exchange-traded funds (ETFs) with the best returns over the past months, and only if they beat cash over that time ("dual momentum", Antonacci 2014; time-series momentum across assets, Moskowitz, Ooi and Pedersen 2012). These ETFs trade on NSE and anyone can buy them, so this is also the simplest rule here a person could actually follow.

**What has been seen before.** The Nifty's own trend rules on 2007 onwards (round 5) and sector rotation on 2011 onwards (round 6) are known; neither held gold. No ETF prices have been looked at.

## The bar

Rounds 1 to 55 and the fund test made 119 tests. Round 56 adds 1 idea, so **120 tests**, and a rule passes only if, on the test years, its mean monthly return is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 120 = 0.000417**. The return is judged **over cash**: while invested, the book earns the ETFs' returns less a cash rate of **6.5% a year** (roughly the average 91-day Treasury bill rate over these years; no rate series is on the allowed sites), and nothing while in cash. So a rule must beat a bank deposit, not just make money in a rising market. Its return over simply holding the Nifty ETF is reported as a check.

## The idea (120), and its grid

- **The four ETFs,** daily closes adjusted for splits and dividends from query1.finance.yahoo.com: Nippon India ETF Nifty BeES (NIFTYBEES.NS), Nifty Junior BeES (JUNIORBEES.NS, the Nifty Next 50), Bank BeES (BANKBEES.NS) and Gold BeES (GOLDBEES.NS).
- **The rule:** at each month's last trading day, rank the ETFs by their return over the past L months. Hold the top K in equal rupees, each only if its return beat the cash rate over the same L months; an empty slot sits in cash. Trade at the next day's close, so the book earns from the day after.
- **Costs** per rupee traded, on the change in each holding: buying pays stamp duty (0.015%), exchange and SEBI fees with GST, and 0.1% slippage; selling pays STT on ETFs (0.001%), the same fees and 0.1% slippage.
- **Grid:** L = 6 or 12 months, K = 1 or 2. 4 grid points.

## Data check, fit and test

- **Data check, before the fit:** each ETF must have a close on at least 95% of the Nifty's trading days from its first listed day in the fit years. Any day an ETF's adjusted close moves more than 15% is listed. On such a day, where the matching index (Nifty, Nifty Next 50 or Nifty Bank, already downloaded) moved by more than 5 points less, it is a missed split and the ETF's return that day is replaced by the index's; for Gold BeES, which has no index here, it is set to zero. The days changed are reported.
- **Fit:** months January 2008 to December 2016, the first with a year of every ETF's history behind it. A grid point qualifies with a Newey-West t of at least 2 and more than half its calendar years up. Among qualifiers, the highest fit Sharpe ratio is frozen in a commit.
- **Test:** months January 2017 to November 2026, run once, only if something is frozen. Checks reported with it: twice the costs, 2017 to 2021 and 2022 on separately, the return over holding Nifty BeES, the cash rate at 5% and 8% a year, and how often each ETF and cash was held.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. ETF download and data check, committed.
4. Fit, and the frozen rule if any, committed.
5. Fit years before costs (description only).
6. Test once, committed as run, if anything was frozen.
7. Write-up.
