# Round 14 plan: who holds Nifty futures

Written and committed before any of the data below was downloaded. Rounds 12 and 13 found that single-stock options carry a premium that their trading costs take. Round 14 goes back to the cheapest thing to trade in India, the Nifty future (about 8 bps a round trip, round 5), and gives it a signal no earlier round has used.

## The idea

Every evening NSE publishes how much index-futures open interest each kind of trader holds, long and short: clients (mostly retail), proprietary desks (Pro), domestic institutions (DII) and foreign portfolio investors (FII). Indian traders watch the FII numbers closely, and studies of Indian markets find that foreign flows move and lead the market (for example Chakrabarti 2001 and Bose and Coondoo 2004 on FII flows; Kaniel, Saar and Titman 2008 on retail trading as a contrarian signal in the US). Whether NSE's own positioning file predicts the next weeks' Nifty return after costs has not been tested here.

## The bar

Rounds 1 to 13 and the fund test made 71 tests. Round 14 adds 3 ideas, so **74 tests**, and a rule passes only if, on the unseen test years, its mean monthly return beyond the market is positive, it makes money in more than half the calendar years, and its one-sided Newey-West p-value (6 lags, monthly returns) is below **0.05 / 74 = 0.000676**.

## Data

- **Positions:** NSE's daily "participant wise open interest" file, `https://nsearchives.nseindia.com/content/nsccl/fao_participant_oi_DDMMYYYY.csv`, one per trading day, from the first day it is available. From each file, for the rows Client, Pro, DII and FII: "Future Index Long" and "Future Index Short" (contracts).
- **Prices and costs:** round 5's Nifty series, carry and costs unchanged (Yahoo Finance's Nifty 50 index as the futures price, carry of 5% a year, 1.66 bps a buy and 6.46 bps a sell).

## Timing

A file for day t is published after the close. A rule rebalances at the close of the last trading day of each week, using the newest file dated **before** that day, and holds to the next week's last close (round 5's weekly convention). So a signal is always at least one full trading day old when traded.

## Windows

- **Fit:** from the first day both the file and Nifty exist to 31 Dec 2018.
- **Test, once:** 1 Jan 2019 to the last Nifty close.

## Data check, before the fit

The files must cover at least 95% of Nifty trading days in each window, and the fit window must hold at least 4 calendar years. A missing file means the latest earlier file is used. If a check fails, an amendment is committed before the fit; it may move the split year but not the ideas or grids.

## Three ideas, 12 grid points

Each idea's signal is computed from the files dated up to the day before each rebalance. "Long-short" holds +1 or −1 Nifty futures; "long-flat" holds +1 or nothing.

72. **Follow the foreign funds.** FII net share s = (long − short) / (long + short) in index futures. Long when s is above its median over the previous L files, short (or flat) when below. Grid: L in {60, 250} × {long-short, long-flat} (4).
73. **Follow the foreign funds' change.** Change in FII net contracts (long − short) over the last W files. Long when it rose, short (or flat) when it fell. Grid: W in {5, 20} × {long-short, long-flat} (4).
74. **Against the retail crowd (mine).** Client net share, defined as in 72. Short (or flat) when it is above its median over the previous L files, long when below. Grid: L in {60, 250} × {long-short, long-flat} (4).

## Fit, freeze and test

Round 5's rules exactly: a grid point qualifies on the fit years with a Newey-West t of at least 2 and more than half its years up; the best qualifying point by Sharpe ratio is frozen with its market beta; frozen rules run once on the test years. The test also reports twice the costs, carry of 3% and 7%, and 2019 to 2022 and 2023 on separately. If nothing qualifies, nothing is tested.

## Order of work

1. This plan, committed.
2. Code and tests, committed.
3. Download, then the data check, committed (with any amendment).
4. Fit and freeze, committed.
5. Test once, committed as run.
6. Write-up.
