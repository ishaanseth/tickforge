# tickforge: where things stand (17 December 2026)

Update, 19 December 2026: a review found round 62's parts B and C traded at the close their signal was read from. Under the stricter rules in [`METHOD.md`](METHOD.md), which trade at the next close, the book earns 5.8% a year with a p of 0.00055, above the bar of 0.000397, so it does not pass. Rounds from 63 follow those rules.

Update, 18 December 2026 (later): round 62 passed. A book of four weak Indian edges (selling the dearest stock options, two last-day stock-futures rules and an ETF switch), weighted on 2016 to 2020 and tested once on 2021 to November 2026, earned 5.9% a year after costs with a Sharpe of 1.70 and a one-sided p of 0.0003, below the bar of 0.0004 set by 126 tries, and rose in all six years. It fails at twice the costs (p 0.17) and two of its parts were 0.91 correlated in the test; the README's round 62 section has the details.

Update, 18 December 2026: the search restarted from round 31. The repo is now public, so GitHub Actions runs for free again. The text below was written at the pause after round 30 (17 December) and its tables stop there; round 31 is in the README.

The search for a strategy was **paused after round 30**. GitHub Actions had stopped running on 17 December because the account's included minutes for private repos ran out and its budget is $0 (see "CI" below). Nothing is broken in the code: on this machine `ruff`, `mypy` and all 276 pytest tests pass at commit `86da8b9`, and the last green CI run was `dab8b9c`.

The restart plan is [`NEXT_STEPS.md`](../NEXT_STEPS.md).

## What the repo contains

- **A C++20 limit-order-book engine** that replays Nasdaq TotalView-ITCH 5.0 with invariant audits (8.35 million messages, zero violations), with typed Python bindings.
- **Microstructure studies on real AAPL, MSFT, INTC and CSCO days:** order-flow imbalance, the micro-price, propagator models, fill-time survival with competing risks, multi-exponential Hawkes kernels, the queue-reactive model, and a mid-move forecasting benchmark.
- **Rounds 1 to 30 of a strategy search**, each run the same way: plan committed first, then code and tests, then a data check, then a fit on early years, then a frozen rule, then one test on later years that the rule never saw. Every table in the README is written by a script from JSON files in `results/`.
- **The Indian data machinery** (rounds 5 to 30): Nifty and Bank Nifty futures with today's Indian charges (STT, stamp duty, exchange fees, GST, slippage), NSE's own option prices, NSE's daily share and delivery files from 2007, and NSE's daily F&O files from 2016, with a monthly long-short stock-futures book (round 10's machine) that later rounds reuse.

## The rounds in one table

94 ideas or tests counted so far. None passed.

| Rounds | Market | What was tried | Best result | Verdict |
|---|---|---|---|---|
| 1 | Nasdaq, 4 stocks | Queue-aware market making, tuned on one day, tested on 5 | Only INTC at 10 µs ended ahead, by $323, with the top rebate | Fails |
| 2 | Nasdaq, all stocks | Auction imbalance, index lead-lag, intraday flow, late-day reversal | Two rules ahead on 13 test days, each total from one day | Fails |
| 3 | US, daily since 1926 | 13 ideas incl. my residual industry momentum | 4.2% a year after costs, 2000 to 2026, p = 0.026 | Near miss |
| 3 (check) | 21 non-US markets | Same rule, unchanged | 2.3% a year, p = 0.11, lost money from 2000 | Dropped |
| 4 | Europe, Japan, Asia Pacific | Momentum only after a 3-year market rise, and 3 more | 3.5% a year, p = 0.016 | Near miss |
| Fund test | Real ETFs | Long IMTM, short EFA from 2015 | 1.4% a year, p = 0.27 | Fails |
| 5 | Nifty futures | 14 calendar ideas (month turn, Monday close, ...) | 0.7% a year beyond the market | Fails |
| 6 | NSE sectors, midcaps | 8 ideas | Low-volatility sectors 3.8% a year, p = 0.044 | Near miss |
| 7 | Nifty options | 6 option-selling ideas | Hedged monthly straddle 2.9% a year, p = 0.012 | Near miss |
| 8 | 200 NSE shares | 6 stock-picking ideas, bought against Nifty | Low volatility 1.7% a year, p = 0.16 | Fails |
| 9 | Bank Nifty, Nifty weeklies | Round 7's frozen straddle, no refit | **Nifty weekly: 3.4% a year, p = 0.0033, up all 8 years** | **Closest of all** |
| 10 | NSE stock futures | 5 option and futures signals, long-short | Call-put volatility spread: 7.6% fit, −0.9% test | Fails |
| 11 | Stock futures | Round 10's losing rule reversed, 2 reversals | Reversed rule −9.0% a year on test | Fails |
| 12 to 13 | Stock options | Delta-hedged straddles, hedged daily, weekly or never | 13% a year before costs, 1.8% to 3.1% after | Not tested |
| 14 | Nifty futures | Who holds index futures (FII, clients) | All lost money on fit years | Not tested |
| 15 to 16 | Stock futures | Betting against beta, lottery stocks, steady winners | BAB 23.9% fit (t 1.93), beta-neutral −6.1% test | Fails |
| 17 to 20 | NSE shares, stock futures | Same-month seasonality, volume bursts, neglected stocks | Selling neglected futures vs Nifty −1.1% test | Fails |
| 21 to 22 | Nifty | Moon phases | Positive but t under 1; study's own rule −3.6% test | Fails |
| 23 to 24 | NSE shares | Steady momentum, last month's winners | Last month's winners −7.0% test | Fails |
| 25 | Stock futures | Pairs: lagging the usual peers | About −4% a year on fit | Not tested |
| 26 to 27 | Stock futures | Delivery share rising | 9.5% fit (t 1.90), −5.6% test | Fails |
| 28 | Stock futures | Overnight moves | Fading risers 5% to 9% fit, t under 1 | Not tested |
| 29 | Stock futures | Rollover above its usual at expiry | **10.1% fit (t 3.07)**, −1.3% test | Fails |
| 30 | Stock futures | Amihud illiquidity, hard-to-trade long | −15% to −22% a year on fit | Not tested |

## The near misses, and why each failed

- **Nifty weekly hedged straddle (round 9).** The best result in the repo: 3.4% a year of notional from 2019 to 2026, up in every year, p = 0.0033. The bar at that point was 0.00088. At twice the costs it kept only 0.4% a year, so the edge is about the size of the trading costs. Weekly expiry rules have changed since 2024, so check what still lists before reusing it.
- **Hedged monthly Nifty straddle (round 7).** 2.9% a year, p = 0.012 against 0.00106. Same story as round 9 with fewer, larger trades.
- **Low-volatility sectors (round 6).** 3.8% a year, p = 0.044 against 0.0012, and up in only 4 of 8 years.
- **Residual industry momentum (round 3) and gated momentum (round 4).** Real but small in the US and Europe, and they faded after 2000 and on non-US data.
- **Fit-year winners on stock futures (rounds 10, 15, 26, 29).** Each looked good on 2016 to 2020 expiries (7.6%, 23.9%, 9.5%, 10.1% a year) and lost money on 2021 to 2026. Round 29 had the cleanest fit (t 3.07, 4 of 5 years up) and still lost 1.3% a year.

## Lessons

1. **Costs decide almost everything in India.** Option premium is there before costs (13% a year on stock straddles in round 12) and mostly gone after (3.1%). The best rule of all (round 9) is about as large as its costs. Any idea that trades every day or every week starts far behind.
2. **Buying alone is a handicap.** An equal-weight basket of the 200 most traded NSE shares, bought against a short Nifty future, lost 5.7% a year beyond the market on 2009 to 2016 before any signal, so long-only stock rounds started deep in the red. The long-short stock-futures book (round 10's machine) removes that handicap and is the right base for stock ideas.
3. **The fit window for stock futures is short.** 2016 to 2020 is 54 monthly periods and includes the 2020 crash. A t of 2 there is weak evidence: four rules cleared or nearly cleared it, and all four lost on 2021 to 2026. A fit needs to be very strong, and simple, to mean much.
4. **Rules that worked in US papers often reverse in India.** Overnight risers (round 28), hard-to-trade shares (round 30) and busy shares (rounds 18 and 19) all did the opposite of the US findings among large Indian shares.
5. **What wins on one setting and not its neighbour is noise.** Round 29 earned 10.1% a year with 10 stocks a side and −0.3% with 20.

## The luck bar now

Every idea counts, tested or not, and a rule passes only if its one-sided Newey-West p on the test years is below 0.05 divided by the number of ideas so far (Bonferroni). After round 30 that is **0.05 / 94 = 0.000532**; the next idea makes it 0.05 / 95 = 0.000526.

That bar means a t of about 3.3 on the test years. For a monthly strategy that is a yearly Sharpe ratio of about **1.34 over 6 test years**, 1.04 over 10 years or 0.73 over 20. Most real, published anomalies after costs run at a Sharpe of 0.3 to 0.8, so on 6 years of Indian stock-futures data almost nothing can pass, however real. The bar should not be loosened after 94 failures, because that would be moving the goalposts. The ways forward are longer test histories (Nifty and NSE shares go back to 2007, the Sensex to 1997) and ideas with large, simple, cheap-to-trade effects.

## CI

GitHub Actions ran on every push to `main`: 7 jobs a run, including one on macOS, which GitHub bills at 10 times the Linux rate for private repos. With 173 runs between 15 and 17 December (a push for each step of each round), the account's included minutes ran out. The fix options are in [`NEXT_STEPS.md`](../NEXT_STEPS.md).

## Data

`data/` is gitignored and lived only on the machine that ran the rounds. The downloaded Indian, Kenneth French and fund data (about 3.4 GB, mostly NSE's own zip files and the round caches) has been copied in 450 MB parts to the project's shared folder as `tickforge-data/india-data.tar.part-*`. The Nasdaq ITCH days (about 10 GB) were not copied; `make data-study` downloads them again if a US round is ever needed.
