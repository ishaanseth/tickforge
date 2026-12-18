# Round 54 plan: shares in the month they usually pay a dividend

Written and committed before any dividend data was downloaded or any rule was run. Shares tend to rise in the months they are expected to pay a dividend, judged by whether they paid one in the same month a year earlier (the "dividend month premium", Hartzmark and Solomon 2013). The usual explanation is investors who want dividends buying just before them. Indian companies mostly pay once a year, after their annual meetings in July to September, so which month a share pays is easy to predict.

**What has been seen before.** Nothing about dividend dates has been looked at in any earlier round. The futures book and its returns from 2016 on are known from rounds 10 onwards.

## The bar

Rounds 1 to 53 and the fund test made 117 tests. Round 54 adds 1 idea, so **118 tests**, and a rule passes only if, on the test years, its mean monthly return is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 118 = 0.000424**. The return is judged **as it is, with no market adjustment** (beta fixed at 0); the book holds equal rupees long in shares' futures and short in Nifty futures. Its beta to the market is reported as a check.

## The idea (118), and its grid

- **Dividend dates:** the ex-dividend dates Yahoo lists for each share with stock futures, fetched by its NSE symbol from query1.finance.yahoo.com once, and saved. A share with no Yahoo history (for example after a name change) has no signal and is never held. A share whose history Yahoo has but which shows no dividend in the window counts as not expected to pay.
- **The book:** round 10's monthly periods, from the day after one monthly expiry to the next, with round 10's stock futures returns and costs. For each period, the shares expected to pay are those with an ex-dividend date in the same calendar window one year earlier (the period's entry and exit dates less one year). The book buys all of them that have a future in that period, in equal rupees, and sells Nifty futures of the same value, paying Nifty futures costs each period too. A period with fewer than **5** such shares is skipped and counts as zero.
- **Grid:** "last year" (a dividend in the window one year earlier), and "two years" (a dividend in the window both one and two years earlier). 2 grid points.

Futures prices already allow for dividends the market expects, so no dividend is added to the returns. Where NSE adjusted a future for a large dividend, round 10's corporate-action rule already uses the share's price move instead, which leaves the dividend out; that is a small bias against the idea and is kept.

## Data check, fit and test

- **Data check, before the fit:** the share of futures symbols with a Yahoo history, and the share of fit periods with fewer than 5 shares expected to pay. If more than 10% of fit periods would be skipped under a grid point, that point cannot qualify (round 10's usual limit).
- **Fit:** expiries July 2016 to December 2020. A grid point qualifies with a Newey-West t of at least 2, more than half its calendar years up and at most 10% of periods skipped. Among qualifiers, the highest fit Sharpe ratio is frozen in a commit.
- **Test:** expiries January 2021 to November 2026, run once, only if something is frozen. Checks reported with it: twice the costs, 2021 to 2023 and 2024 on separately, the beta to the market, the mean number of shares held, and the return in the July to September periods against the rest.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Dividend download and data check, committed.
4. Fit, and the frozen rule if any, committed.
5. Fit years before costs (description only).
6. Test once, committed as run, if anything was frozen.
7. Write-up.
