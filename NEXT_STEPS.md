# Restarting the search on 1 January 2027

Everything needed to start round 31 without re-deriving anything. The state of play and the lessons so far are in [`docs/SUMMARY.md`](docs/SUMMARY.md).

## Before the first round

1. **CI.** GitHub Actions is blocked for this private repo until the account's included minutes reset or the account gets more (see "CI" below). The code does not need CI to run; it is the public record that the checks pass.
2. **Data.** Restore the downloaded data instead of fetching it again (about 3.4 GB, mostly NSE's own files):

   ```
   (cd /mnt/project-files/tickforge-data && sha256sum -c SHA256SUMS)
   mkdir -p data && cat /mnt/project-files/tickforge-data/india-data.tar.part-* | tar -xf - -C data
   ```

   The first line checks each part against the checksums saved with it. `cat` joins the parts in order and `tar -xf - -C data` unpacks them into `data/`, caches included, so no round has to rebuild them. If the parts are gone, `make data-india data-india6 data-nseopt data-nsecm data-nsefo data-nseoi` fetches everything again from `query1.finance.yahoo.com` and `nsearchives.nseindia.com` (both already allowed); NSE's archive is slow, so allow a few hours.
3. **Check the machine.** `make build && ruff check python tests scripts && mypy python scripts tests && python -m pytest -q` should show 276 tests passing, as at `86da8b9`.
4. **Data through December 2026.** The NSE files run to 16 December 2026. Leave them there: the test years of every round below end where rounds 10 to 30 ended, so no result moves when new days arrive.

## The rules every round keeps

- Plan committed before any code runs on the data; amendments only before the fit, each in its own commit.
- Every idea counts toward the bar, tested or not. Round 31 is idea 95, so its bar is **0.05 / 95 = 0.000526**; round 32's is 0.05 / 96, and so on.
- A rule passes only with a positive mean beyond the market on the test years, more than half its years up, and a one-sided Newey-West p (6 lags) below the bar. The bar is not loosened.
- Today's Indian costs, as in rounds 5 and 10. Twice the costs is always reported.
- Commits as Ishaan Seth with `ishaanseth@users.noreply.github.com`.

## The next rounds, in order

Ideas that need no new site come first, so round 31 can start the day CI is back. Each reuses a machine that already exists.

| Round | Idea (number) | Machine | Fit / test | Data | New site needed |
|---|---|---|---|---|---|
| 31 | 52-week high (95) | Round 10's long-short stock futures | 2016-20 / 2021-26 | Round 8 share files, round 10 cache | None |
| 32 | Pre-holiday days on Nifty (96) | Round 5's Nifty futures | 2007-16 / 2017-26 | Round 5 Nifty data | None |
| 33 | Option volatility term structure (97) | Round 12's delta-hedged straddles | 2016-20 / 2021-26 | Round 9's F&O files | None |
| 34 | Industry momentum in India (98) | Round 10's long-short stock futures | 2016-20 / 2021-26 | Round 8 share files, industry labels | `www.niftyindices.com`, or none with the fallback |
| 35 | Pre-Fed-announcement drift on Nifty (99) | Round 5's Nifty futures | 2007-16 / 2017-26 | Round 5 Nifty data, Fed meeting dates | `www.federalreserve.gov` |
| 36 | RBI policy days on Bank Nifty (100) | Round 5's index futures | 2007-16 / 2017-26 | Round 5 data, RBI policy dates | `www.rbi.org.in` |
| 37 | Nifty 50 additions (101) | Round 8's share baskets against Nifty | 2009-16 / 2017-26 | Round 8 share files, index change dates | `www.niftyindices.com` |

### Round 31: near the 52-week high (George and Hwang, 2004)

- **Why:** US shares trading close to their 52-week high keep rising, because traders anchor to that high and under-react to good news. It is a slow, monthly signal, so costs are low, and no round has used it.
- **Score:** each share's price over its highest price in the last 250 share-file days, built from round 8's daily returns, which allow for splits (a cumulative product), so a split does not create a false high. Needs 200 of the 250 days, on round 8's calendar, as round 26's amendment did.
- **Book:** buy the N closest to their high, sell the N furthest, N = 10 or 20. 2 grid points.
- **Code to copy:** `r30.py` (round 8 history on round 10's machine) with the score swapped.

### Round 32: the day before a market holiday (Ariel, 1990)

- **Why:** shares tend to rise on the last trading day before a holiday. Indian markets close for about 15 weekday holidays a year (Diwali, Holi, Eid and others), which gives about 150 events in each of the fit and test windows.
- **Rule:** hold the Nifty future from the close two trading days before a weekday holiday to the close the day before it. A holiday is a weekday with no NSE trading in round 5's Nifty file; the data check compares the count per year with 10 to 20 and lists the dates.
- **Grid:** hold 1 day or 2 days. 2 grid points.
- **Code to copy:** round 5's calendar rules in `r5ideas.py`.

### Round 33: the slope of option volatility across expiries (Vasquez, 2017)

- **Why:** US delta-hedged straddles earn more when the next month's implied volatility is above this month's, and less when the curve is inverted. Round 12 found the option premium real before costs and too small after; sorting by slope may pick the straddles where the premium is larger.
- **Score:** each stock's at-the-money implied volatility on the next expiry less the near expiry, on the entry day.
- **Book:** round 12's machine: sell the N straddles with the most inverted slope and buy the N with the steepest, delta-hedged daily. N = 10 or 20. 2 grid points.
- **Data check first:** that round 9's F&O files give both expiries' at-the-money options for at least 80 stocks on 90% of entry days.

### Round 34: industry momentum in India (Moskowitz and Grinblatt, 1999)

- **Why:** round 3's near miss in the US was a residual industry momentum rule of my own. Indian stock futures have never been sorted by their industry's past return.
- **Score:** the past 12-month return, skipping the latest month, of each stock's industry; buy stock futures in the best industries, sell the worst.
- **Data:** industry labels from NSE's sector index constituent lists, which needs `www.niftyindices.com`. Those lists are today's, so a stock's industry is assumed fixed; the plan has to say so. **Fallback with no new site:** peer groups from return correlations on 2009 to 2015, as round 25 built them.

### Round 35: before US Federal Reserve announcements (Lucca and Moench, 2015)

- **Why:** US shares rose in the 24 hours before Fed rate announcements, and the drift has been reported in other markets. The Fed announces after the Indian close, so the Indian day of the announcement is the window.
- **Rule:** hold the Nifty future from the close the day before an announcement to the close on the announcement day. About 8 events a year.
- **Data:** the Fed's meeting calendar from `www.federalreserve.gov`. This is the idea the pending question on that site is for.

### Round 36: Reserve Bank of India policy days

- **Why:** the same drift may appear before the RBI's own policy announcements, which come during Indian trading hours, and Bank Nifty is the index most tied to rates.
- **Rule:** hold the Bank Nifty future from the close two days before to the close the day before an RBI policy announcement. About 6 to 8 events a year.
- **Data:** the RBI's policy dates from `www.rbi.org.in`.

### Round 37: shares added to the Nifty 50 (Shleifer, 1986)

- **Why:** index funds must buy a share between the day its addition is announced and the day it joins. The effect is known to have shrunk, so this round has low odds and is last.
- **Rule:** buy each added share at the close after the announcement and sell at the close before it joins, against a short Nifty future.
- **Data:** announcement and effective dates from `www.niftyindices.com` press releases; about 4 to 8 additions a year, so power is low.

## Ideas set aside, so they are not picked again by mistake

- Futures trading above their share price (basis): too close to round 10's calendar spread (idea 61).
- Short-selling files from NSE: nearly empty; the 2019 files say "No records".
- Any rule tuned again on rounds 9 or 29's test years: those years are used up for those ideas.

## CI

Each push to `main` ran 7 jobs, one of them on macOS, which GitHub bills at 10 times the Linux rate for private repos. Ways to get it running again, for Ishaan to choose:

- **Wait for the reset.** The included minutes reset at the start of the account's next monthly billing cycle; Settings > Billing and licensing > Usage shows the usage.
- **GitHub Pro through GitHub Education.** The Student Developer Pack includes GitHub Pro, which raises the allowance for private repos from 2,000 to 3,000 minutes a month at no cost. The account already has it, and all 3,000 were used.
- **Use fewer minutes (a change to `.github/workflows/ci.yml`):** skip CI on commits that only touch `docs/` or `results/` (the plan and result commits), and run the macOS job only by hand or weekly. That cuts each round from about 7 runs to 2, and each run's cost by about half.
- **Make the repo public:** standard runners are free for public repos, macOS included. This is the route chosen on 18 December.

## References

- Ariel, R. A. (1990). High stock returns before holidays: existence and evidence on possible causes. *Journal of Finance* 45(5), 1611-1626.
- George, T. J. and Hwang, C.-Y. (2004). The 52-week high and momentum investing. *Journal of Finance* 59(5), 2145-2176.
- Lucca, D. O. and Moench, E. (2015). The pre-FOMC announcement drift. *Journal of Finance* 70(1), 329-371.
- Moskowitz, T. J. and Grinblatt, M. (1999). Do industries explain momentum? *Journal of Finance* 54(4), 1249-1290.
- Shleifer, A. (1986). Do demand curves for stocks slope down? *Journal of Finance* 41(3), 579-590.
- Vasquez, A. (2017). Equity volatility term structures and the cross-section of option returns. *Journal of Financial and Quantitative Analysis* 52(6), 2727-2754.
