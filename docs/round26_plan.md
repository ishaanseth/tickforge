# Round 26 plan: rising delivery against falling delivery, long and short in stock futures

Written and committed before this score was run on any stock future. NSE publishes, for each share and day, the part of the traded quantity that was taken for delivery rather than squared off the same day. Round 8 scored NSE's 200 most traded shares by how far their delivery share over the last 20 trading days had risen above its mean over the last 250 (idea 50, my own), and bought the 20 or 40 with the largest rise, or the largest fall, against a short in Nifty futures. On its fit years, 2009 to 2016, every setting lost money beyond the market, but the largest rise lost 6.7% to 8.0% a year and the largest fall lost 10.2% to 12.8%. Round 24 then found that any buy-only book on that machine started about 5.7% a year behind. **I chose this round after seeing those numbers:** buying the rise and selling the fall would have gained about 4% to 5% a year on 2009 to 2016, as a difference of two separate books. Round 10's long-short stock-futures book runs from July 2016 and has never been given this score, and round 8 never ran delivery on any year after 2016.

## The bar

Rounds 1 to 25 and the fund test made 89 tests. Round 26 adds 1 idea, so **90 tests**, and a rule passes only if, on the test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags) is below **0.05 / 90 = 0.000556**.

## The idea (90), and its grid

Round 10's machine, unchanged: monthly periods from one stock-futures expiry to the next, buy the N highest scores and sell the N lowest in equal rupees, round 10's costs and its rule that a period needs scores for at least 4N stocks.

- **Score:** round 8's, on each stock future's own share, matched as round 19 matched traded value: the share's mean delivery share over the last 20 trading days up to the signal day less its mean over the last 250. A share needs a delivery figure on at least 15 of the 20 days and 200 of the 250, as in round 8.
- **Side:** buy the largest rises, sell the largest falls. Only this side; the other would be the bet round 8's fit years argued against.
- **Grid:** N = 10 or 20. 2 grid points.

## Data check, fit and test

As in rounds 19 and 25:

- **Data check, before the fit:** at least 90% of fit periods must have 80 or more stocks with a score and a return (4N at N = 20). If not, the N = 20 point is dropped and still counted.
- **Fit:** expiries July 2016 to December 2020. A grid point qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of its periods skipped. Among qualifiers, the highest fit Sharpe ratio is frozen in a commit, with its beta.
- **Test:** expiries January 2021 to November 2026, run once, only if something is frozen, with round 10's checks: twice the costs, 2021 to 2023 and 2024 on, the book with no market adjustment, and each side against the market.
- **Description only, not a test:** the fit years before costs.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Data check, committed.
4. Fit, and the frozen rule if any, committed.
5. Test once, committed as run, if anything was frozen.
6. Write-up.

## Amendment 1 (before the fit, after the data check)

The data check failed: 11 of 54 fit periods (July 2016 to May 2017) had no scored stock at all. The code counted the 250 days of history on round 10's own calendar, which starts in 2016, so no stock had 250 days behind it until mid-2017. No return was looked at; the check counts stocks only (`results/round26/data_check.json`, committed as run).

The score is unchanged in meaning, but its days now come from round 8's calendar of NSE share files, which starts in October 2007: the 20 and 250 trading days are those ending on the signal day in round 8's files. The data check is run again on this code before the fit, under the same rule. If it fails again, the N = 20 point is dropped as the plan says.
