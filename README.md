# tickforge

**A C++20 limit-order-book engine and market-microstructure research lab, run on real Nasdaq TotalView-ITCH 5.0 data: L3 replay with invariant audits, order-flow imbalance, the Stoikov micro-price, propagator and transient-impact models, noise-robust volatility, fill-time survival analysis, the queue-reactive model, power-law Hawkes kernels, and queue-aware market-making and execution backtests, with typed Python bindings.**

tickforge rebuilds the full order book from every ITCH message, checks it against exchange invariants, and then asks the questions a desk asks of real order flow: how much of a price move is explained by order-flow imbalance, what the fair price is when the queues are lopsided, how long the market remembers a trade, how likely a resting order is to fill before its owner gives up, and whether a market maker sitting in the real queue, with real latency, would have made money. The answer to the last one is no: rules tuned on one day and frozen before testing lose on five more days unless they get the largest exchange rebate, and the repo shows why.

**Every number and figure below was produced by the scripts in this repo.** The real-data results use the full-day Nasdaq ITCH files for 30 Jul 2019 (used to fit) and 30 Aug 2019 (held out) for AAPL, MSFT, INTC and CSCO. Tables between `<!-- begin -->` / `<!-- end -->` markers are written by [`scripts/report_tables.py`](scripts/report_tables.py) from [`results/real/studies.json`](results/real/studies.json), and the strategy table by [`scripts/strategy_report.py`](scripts/strategy_report.py); nothing is typed in by hand. A separate, clearly labelled section uses the documented Hawkes-driven simulator as a test bed.

### Status

The strategy search restarted on 18 December 2026 after a short pause for CI minutes. Round 62's book of four weak Indian edges passed its one test as run, but not once it trades at the close after each signal (p 0.00055 against a bar of 0.0004), so no rule has passed under the point-in-time rules in [`docs/METHOD.md`](docs/METHOD.md), which every round from 63 follows. By round 249, 339 ideas or tests had been tried and none passed; the bar is now p below 0.000147. Round 119's Bank Nifty strangles (6.4% a year out of sample, p 0.0023) and round 66's 52-week high (12.7% a year, p 0.061) came closest. Round 62's book and round 66's rule keep paper records from January 2027 in [`paper/`](paper/), with no money in. The rounds are also on a [dashboard](https://ishaanseth.github.io/tickforge/). [`docs/SUMMARY.md`](docs/SUMMARY.md) sums up every round, the near misses and the lessons; [`NEXT_STEPS.md`](NEXT_STEPS.md) is the plan for the next rounds, with the data each needs.

### What the real data says

- **The book is exact.** 8.35 million messages over 8 symbol-days replay with zero invariant violations and every share conserved.
- **Order-flow imbalance explains most 1 s price moves.** On the held-out day, the integrated OFI across 10 levels explains 69% (AAPL) to 95% (INTC) of the variance of 1 s mid changes, against 41% to 73% for the best level alone.
- **The micro-price helps for the next move, not on a clock.** It cuts the error in predicting the mid after its next change by 3% to 6% for MSFT, INTC and CSCO, but is worse than the plain mid 1 s ahead for INTC (+32%) and CSCO (+13%).
- **The market has long memory.** Market-order signs stay correlated for hundreds of trades (power-law exponents 0.26 to 0.75), and a propagator fitted to that memory reproduces the measured response function to within 0.01 to 0.09 ticks.
- **Kaplan-Meier overstates fill probabilities 2.7 to 6 times.** Treating cancels as competing risks, an AAPL order at the front of the queue has a 17% chance of a fill within 10 s, not the 46% a naive survival curve gives.
- **One exponential is not enough.** Six exponential kernels per pair (a power law in all but name) halve the Hawkes time-rescaling KS statistic and raise the branching ratio from 0.66 to 0.88.
- **The queue-reactive model of Huang, Lehalle & Rosenbaum fails here**, generating less than half the observed price moves on INTC and CSCO.
- **Every market-making policy loses money on the held-out day**, because fills are adversely selected: 1 s markouts are −0.35 to −0.76 c/share. Using the micro-price to stop quoting the side about to be picked off cuts the loss per share by about 70% against GLFT for MSFT and CSCO, but does not make it positive.
- **No strategy tested here reliably makes money.** A queue-aware maker tuned on 30 Jul, checked on 30 Aug and frozen in a commit loses on five untouched days without a rebate. Only INTC at 10 µs latency ends ahead, by $323 with Nasdaq's top rebate tier, which is not significant across five days.
- **Eight ideas, still no reliable edge.** Round 2 scanned every Nasdaq stock on 21 days, tuned five more ideas (auction imbalances, index lead-lag, intraday flow, late-day reversal) on 2019-20 and tested the two that qualified once on 13 days from 2021 to 2026. Both end ahead ($2,041 and $1,282), but each total comes from one day and neither is significant.
- **Thirteen ideas, one near miss.** Round 3 moved to daily returns since 1926 so rules could be tested on 27 unseen years. A residual industry momentum rule of my own earned 4.2% a year after costs on 2000 to 2026 (Sharpe 0.40, p = 0.026), which is not enough once 13 tries are allowed for; three published ideas did worse.
- **The near miss did not hold up outside the US.** Run once, unchanged, on 21 non-US country markets from 1979 to 2025, the same rule earned 2.3% a year after costs (p = 0.11) and lost money from 2000 on, so it is dropped.
- **Eighteen ideas, still no reliable edge.** Round 4 tuned four more ideas on Europe, Japan and Asia Pacific from 1990 to 2006 and tested three once on 2007 to 2026. Momentum held only after a three-year market rise came closest, at 3.5% a year after costs (Sharpe 0.46, p = 0.016), short of a bar that allows for 18 tries; its verdict turns on an assumed cost of holding momentum.
- **On real funds it fails.** Run once on long IMTM, short EFA from 2015, with the funds' own fees in the prices, the same rule earned 1.4% a year (p = 0.27) and made money in 6 of 12 years. The real momentum fund did not cost more than assumed; the rule simply earned little after 2015.
- **India: fourteen more ideas, none passes.** Round 5 traded Nifty futures with today's Indian charges (STT, stamp duty, exchange fees, GST, slippage), tuned on 2007 to 2016 and tested once on 2017 to 2026. Three ideas qualified; the best, buying for the last two days of a month and the first of the next, earned 0.7% a year beyond the market (p = 0.38). Buying at Monday's close and selling at Tuesday's lost money even on the fit years.
- **Indian sectors and midcaps: eight more ideas, none passes.** Round 6 held sector and midcap baskets against a short Nifty future, with delivery charges and the monthly futures roll. Only low-volatility sectors qualified on 2011 to 2018; on 2019 to 2026 it earned 3.8% a year beyond the market with p = 0.044, against a bar of 0.0012, and made money in 4 of 8 years.
- **Selling Nifty options: six more ideas, none passes, one comes close.** Round 7 used NSE's own daily option prices. Selling the monthly at-the-money straddle and hedging its direction daily with Nifty futures earned 2.9% a year of notional beyond the market on 2017 to 2026 (p = 0.012, 7 of 10 years up), short of the bar of 0.00106 that 47 tests set.
- **Picking Indian stocks: six more ideas, none passes.** Round 8 bought baskets of the 200 most traded NSE shares against a short Nifty future, using NSE's daily share and delivery files. A first run showed low volatility passing, but the hedge had counted futures carry as gain; corrected, it earned 1.7% a year beyond the market on 2017 to 2026 (p = 0.16) against a bar of 0.00094 that 53 tests set.
- **The closest rule, on new Indian options: four more tests, none passes.** Round 9 ran round 7's frozen hedged straddle, with no fit and no changes, on Bank Nifty's monthly options and on Bank Nifty and Nifty weekly options. Nifty weekly came closest of any rule in nine rounds: 3.4% a year of notional from 2019 to 2026 (p = 0.0033), up in all 8 years, short of a bar of 0.00088 that 57 tests set. At twice the costs it kept 0.4% a year, so the edge is about the size of the costs.
- **What India's stock futures and options say: five more ideas, none passes.** Round 10 traded long-short books of stock futures, ranked each month by signals from NSE's own stock option and futures prices. Only the call-put volatility spread qualified on 2016 to 2020 (7.6% a year beyond the market); on 2021 to 2026 it lost 0.9% a year (p = 0.58). The traders' "long build-up" open-interest rule lost 22.5% a year on the fit years, and both directions of the calendar spread and the put-call ratio lost about what their costs take.
- **The traders' rule turned around: four more ideas, none passes.** Round 11 asked whether round 10's losing build-up rule works backwards, since it had lost money in every fit year. Frozen as written, the reversed rule lost 9.0% a year beyond the market on 2021 to 2026 and was up in 1 of 6 years, so round 10's loss was a feature of its fit years and not a reversal to trade. A plain 5-day reversal and a reversal of the expiry day's move did not qualify on 2016 to 2020.
- **Selling option premium on Indian stocks: three more ideas, none qualifies.** Round 12 sold or bought delta-hedged at-the-money straddles on the stocks with the most option open interest. Before costs the premium is there: on 2016 to 2020, selling them on 50 stocks earned 13% a year of notional. After costs, with slippage of 2% of the premium each way, 3.1% was left, with a t of 0.57, so no rule was tested on 2021 to 2026.
- **The same straddles, hedged less often: two more ideas, none qualifies.** Round 13 re-hedged round 12's short straddles weekly or not at all, to cut trading costs. The best setting left 1.8% a year beyond the market on 2016 to 2020, with a t of 0.52, so nothing was tested on 2021 to 2026. The weekly hedge cost less to trade but earned less, and the larger cost was the option legs', which hedging does not change.
- **Who holds Nifty futures: three more ideas, none qualifies.** Round 14 traded the Nifty future weekly on NSE's daily file of index-futures positions held by clients, institutions and foreign investors. Following the foreign investors, following their change and going against clients all lost money beyond the market on 2012 to 2018, and before costs they earned about nothing, so nothing was tested on 2019 to 2026.
- **Signals from the shares' own past: three more ideas, none qualifies.** Round 15 traded round 10's long-short stock-futures book on betting against beta, lottery stocks and steady winners. Betting against beta came close, earning 23.9% a year beyond the market on 2016 to 2020, but its t of 1.93 was just under the 2 needed, so nothing was tested on 2021 to 2026.
- **Betting against beta at a beta of one: one more test, it fails.** Round 16 scaled each side of round 15's betting-against-beta book to a beta of one and tested that fixed rule once. It lost 6.1% a year beyond the market on 2021 to 2026, up in 2 of 6 years (p = 0.70), against a bar of 0.000641 that 78 tests set.
- **The same calendar month a year or more ago: two more ideas, none qualifies.** Round 17 bought the NSE shares that had done best in the coming calendar month in past years. On 2009 to 2016 every setting lost money beyond the market, 6.1% to 8.4% a year, most of it the cost of trading the whole book each month, so nothing was tested from 2017.
- **An unusual burst of trading: two more ideas, none qualifies.** Round 18 bought NSE shares whose trading had jumped, and, as my own idea, shares whose trading had dried up. A jump told nothing about the next month; shares nobody was trading lost 13% to 17% a year beyond the market on 2009 to 2016, so nothing was tested from 2017.
- **The same volume ratio long and short in stock futures: one more idea, none qualifies.** Round 19 bought the stock futures whose shares' trading had jumped and sold those whose trading had dried up. On 2016 to 2020 the better setting earned 3.7% a year beyond the market (t 0.30): selling the neglected shares worked again, but buying the busy ones lost more.
- **Selling neglected stock futures against Nifty: one more test, it fails.** Round 20 sold the 20 stock futures whose trading had dried up most and bought Nifty futures, one rule fixed after seeing rounds 18 and 19 and tested once. It lost 1.1% a year beyond the market on 2021 to 2026, up in 3 of 6 years (p = 0.58), against a bar of 0.000595 that 84 tests set.
- **The moon: one more idea, none qualifies.** Round 21 held Nifty futures near new moons, and in one mode sold them near full moons, after a 48-country study. Every setting made money beyond the market on 2007 to 2016 and on the Sensex from 1997 to 2007, but no t reached 1, so nothing was tested from 2017.
- **The moon study's own rule: one more test, it fails.** Round 22 tested Yuan, Zheng and Zhu's 15-day new-moon and full-moon windows once on 2017 to 2026. It lost 3.6% a year beyond the market, up in 3 of 10 years (p = 0.82), against a bar of 0.000581 that 86 tests set.
- **Momentum that came in small steps: one more idea, none qualifies.** Round 23 bought the NSE winners whose gains had come most steadily, after a US study. Both settings lost 2% to 4% a year beyond the market on 2009 to 2016, so nothing was tested from 2017.
- **Last month's winners: one more test, it fails.** Round 24 bought the 40 NSE shares that rose most in the month just ended, chosen after round 8's losers kept losing, and tested that rule once. It lost 7.0% a year beyond the market on 2017 to 2026, up in 4 of 10 years (p = 0.93), against a bar of 0.000568 that 88 tests set.
- **Shares that lagged their usual companions: one more idea, none qualifies.** Round 25 bought the stock futures whose shares had lagged the shares they usually move with and sold those that ran ahead, after a US pairs study. Both settings lost about 4% a year beyond the market on 2016 to 2020 expiries and were flat before costs, so nothing was tested from 2021.
- **Rising against falling delivery share: one more idea, none qualifies.** Round 26 bought stock futures whose shares' delivery share had risen and sold those where it had fallen, chosen after round 8's buy-only results. At N = 20 it earned 9.5% a year beyond the market on 2016 to 2020 expiries, but its t of 1.90 fell short of 2, so nothing was tested.
- **Round 26's delivery rule, tested once: one more test, it fails.** Round 27 fixed N = 20 after round 26's fit and ran it once. It lost 5.6% a year beyond the market on 2021 to 2026 expiries, up in 1 of 6 years (p = 0.96), against a bar of 0.000549 that 91 tests set.
- **Shares that rise overnight: one more idea, none qualifies.** Round 28 scored stock futures by their shares' overnight moves over the last month. Buying the overnight risers lost 13% to 17% a year beyond the market on 2016 to 2020 expiries; the reverse made 5% to 9% with t under 1, so nothing was tested.
- **How much of each stock future was rolled over: one more idea, it qualifies and fails.** Round 29 bought the stock futures rolled over most above their usual at expiry and sold those rolled over least. With 10 a side it earned 10.1% a year beyond the market on 2016 to 2020 expiries (t 3.07), then lost 1.3% a year on 2021 to 2026 (p = 0.59), against a bar of 0.000538 that 93 tests set.
- **Shares that are hard to trade: one more idea, it does not qualify.** Round 30 bought the stock futures whose shares moved most per rupee traded and sold those that moved least. It lost 15.2% to 21.7% a year beyond the market on 2016 to 2020 expiries, so nothing was tested. The bar is now 0.000532, set by 94 tests.
- **Shares near their 52-week high: one more idea, it does not qualify.** Round 31 bought the stock futures whose shares were nearest their 52-week high and sold those furthest below it. With 10 a side it earned 23.7% a year beyond the market on 2016 to 2020 expiries, but its t of 1.40 fell short of 2, so nothing was tested. The bar is now 0.000526, set by 95 tests.
- **Option volatility across expiries: one more idea, the data cannot test it.** Round 32 meant to sell hedged straddles where the near month's options were dear against the next month's. Second-month stock options barely traded before 2021, so the data check failed and nothing was fitted. The bar is now 0.000521, set by 96 tests.
- **Nifty before Fed announcements: one more idea, it does not qualify.** Round 33 held Nifty futures into each scheduled US Federal Reserve announcement. It earned 1.9% a year on 2007 to 2016 with a t of 1.21, and nothing on the Sensex before 2007, so nothing was tested. The bar is now 0.000515, set by 97 tests.
- **Bank Nifty before RBI announcements: one more idea, nothing there.** Round 34 held Bank Nifty futures into each RBI policy announcement. It earned 0.4% to 1.2% a year on 2007 to 2016, with t below 0.7, so nothing was tested. The bar is now 0.000510, set by 98 tests.
- **Shares added to the Nifty 50: one more idea, nothing there.** Round 35 bought each share announced for the Nifty 50 and sold it to index funds at the close where they buy, against a short Nifty position. It earned 1.1% a year on 2009 to 2016 with a t of 0.26, so nothing was tested. The bar is now 0.000505, set by 99 tests.
- **Shares entering the F&O ban: one more idea, nothing there.** Round 36 bought each share on the first day of its F&O ban and held it for a week or two against a short Nifty position. Before costs it earned up to 16.2% a year on 2009 to 2016, but costs turned every setting into a loss, so nothing was tested. The bar is now 0.000500, set by 100 tests.
- **Shares dropped from the Nifty 50: one more idea, nothing there.** Round 37 bought each share dropped from the Nifty 50 at the close where index funds sell it and held it for 10 or 20 days against a short Nifty position. It earned at most 2.5% a year on 2009 to 2016 with a t of 0.62, so nothing was tested. The bar is now 0.000495, set by 101 tests.
- **Long-term losers: one more idea, and they kept losing.** Round 38 bought the shares with the worst returns over the two years before the last one, expecting them to recover. They lost 22.3% a year beyond the market on late 2010 to 2016 (t −2.11), so nothing was tested. The bar is now 0.000490, set by 102 tests.
- **Long-term winners: one more idea, nothing there.** Round 39 flipped round 38 and bought the shares that rose most over the same window, an idea picked after seeing round 38's fit. It earned −1.6% to 0.3% a year on late 2010 to 2016, so nothing was tested. The bar is now 0.000485, set by 103 tests.
- **After a split or bonus issue: one more idea, data check failed.** Round 40 planned to buy shares after a split or bonus, but Yahoo's list of Indian splits misses many, including some of large companies still listed, so nothing was fitted. The bar is now 0.000481, set by 104 tests.
- **Stock futures against their share: two more ideas, nothing qualified.** Futures dear against their share lagged cheap ones in 2016 to 2020, mostly because a future closes its gap to the share by expiry; the shares themselves barely differed. The cheap side, tried after seeing that, earned 11% to 14% a year after costs but fell just short of the fit bar (t 1.94 at best), so nothing was tested. The bar is now 0.000472, set by 106 tests.
- **Futures trading against share trading: one more idea, nothing qualified.** Buying the stock futures traded least against their share and selling those traded most made between −7% and 0% a year after costs in 2016 to 2020, so nothing was tested. The bar is now 0.000467, set by 107 tests.
- **The futures' gap taken where the book trades: one more idea, nothing qualified.** Round 44 measured round 42's gap at the close where its book trades. The futures still closed the gap, but their shares lagged by about as much, and the best t was 1.41, so nothing was tested. The bar is now 0.000463, set by 108 tests.
- **Shares added to the Nifty Next 50: one more idea, nothing there.** Round 45 bought each share announced for the Nifty Next 50 and sold it at the close where index funds buy, against a short Nifty position. It earned 0.2% a year on 2009 to 2016 with a t of 0.06, so nothing was tested. The bar is now 0.000459, set by 109 tests.
- **Residual momentum: one more idea, nothing qualified.** Round 46 ranked shares on their return beyond what Nifty explains, per unit of their own noise. It made 3.3% a year on 2009 to 2016 where plain momentum lost money, but with a t below 1, so nothing was tested. The bar is now 0.000455, set by 110 tests.
- **Residual momentum in stock futures: one more idea, nothing qualified.** Round 47 ran round 46's score on round 10's long-short futures book. It made 15.7% a year on 2016 to 2020, but almost all of it in 2018 and 2019, with only 2 of 5 years up, so nothing was tested. The bar is now 0.000450, set by 111 tests.
- **Pairs trading in stock futures: one more idea, frozen and failed.** Round 48's 10-pair rule made money in all 5 fit years (5.2% a year, t 2.5), the best fit of any Indian rule, then lost 3.2% a year from 2021, up in 1 of 6 years. The bar is now 0.000446, set by 112 tests.
- **Residual reversal in stock futures: one more idea, nothing frozen.** Round 49 bought the futures that fell most against the market last month and sold those that rose most. It made about 1% a year after costs on 2016 to 2020, with a t below 0.2. The bar is now 0.000442, set by 113 tests.
- **Four weak signals combined: the second strong fit to fail its test.** Round 50 averaged the ranks of betting against beta, lottery stocks, residual momentum and residual reversal in stock futures. It made 24.5% a year beyond the market on 2016 to 2020 (t 3.2, every year up), then 0.5% a year from 2021 (p 0.47). The bar is now 0.000439, set by 114 tests.
- **Selling index options on their last day: one more idea, nothing frozen.** Round 51 sold the at-the-money straddle at the close before each weekly Nifty or Bank Nifty expiry. On the fit years it made at most 1.2% a year of notional after costs, with a t below 0.6. The bar is now 0.000435, set by 115 tests.
- **Plain momentum in stock futures: one more idea, nothing frozen.** Round 52 bought the futures whose shares rose most over a year and sold those that rose least. It made 13.7% a year beyond the market on the periods it could trade, with a t of 0.77, and skipped its first 11 periods for lack of history. The bar is now 0.000431, set by 116 tests.
- **Rotating among the futures signals: one more idea, nothing frozen.** Round 53 held each month only the stock-futures signals whose recent returns were positive. It made 2.9% to 6.3% a year on the fit years, with t-values below 0.8. The bar is now 0.000427, set by 117 tests.
- **The dividend month: one more idea, nothing frozen.** Round 54 bought the futures of shares expected to pay a dividend that month. Too many months had too few payers, and it lost 3.5% to 6.0% a year on the fit years. The bar is now 0.000424, set by 118 tests.
- **Learned weights: one more idea, nothing frozen.** Round 55 weighted four futures signals by their past regression slopes. It made 4.6% to 7.2% a year on the fit years, with t-values below 0.5. The bar is now 0.000420, set by 119 tests.
- **ETFs and gold: one more idea, nothing frozen.** Round 56 switched among four NSE ETFs, gold among them, by their recent returns. The best setting beat cash by 10.0% a year on the fit years with t 1.90, just short of qualifying. The bar is now 0.000417, set by 120 tests.
- **Max pain: one more idea, nothing frozen, but a reversed pattern.** Round 57 traded index futures toward max pain before each expiry. On the last day the index moved the other way, losing 10.0% a year with t −3.88 on the fit years. The bar is now 0.000413, set by 121 tests.
- **Away from max pain: real before costs, gone after them.** Round 58 tested round 57's reversed pattern once on 2021 to 2026: 3.7% a year before costs and up every year, but 0.3% after them. The bar is now 0.000410, set by 122 tests.
- **Stocks and max pain: the strongest pattern before costs so far.** Round 59 found shares move away from their own max pain on the day before the monthly expiry, 6.6% a year before costs with t 4.07 on 2016 to 2020, but only 2.8% (t 1.74) after them, so nothing was frozen. The bar is now 0.000407, set by 123 tests.
- **Fewer shares away from max pain: no better.** Round 60 tried 5 and 10 shares a side instead of 20. Each book made about 6.5% a year before costs, so the smaller ones were only noisier, and none qualified. The bar is now 0.000403, set by 124 tests.
- **The month's winners on the last day: the same pattern, the same costs.** Round 61 bought the month's winning shares on the day before expiry: 8.0% a year before costs, 4.1% after, not enough to qualify. The bar is now 0.0004, set by 125 tests.
- **Round 62: passed as run, not under the stricter rules.** Four weak Indian edges held in one book (selling the dearest stock options, two last-day stock-futures rules and an ETF switch), weighted on 2016 to 2020 and tested once on 2021 to 2026, earned 5.9% a year after costs (Sharpe 1.70, p 0.0003 against a bar of 0.0004, 6 of 6 years up). It is thin: at twice the costs it fails (p 0.17), two of its parts were 0.91 correlated in the test, and traded at the close after each signal, as the method now requires, its p is 0.00055, above the bar.
- **Implied volatility changes: nothing.** Round 63, the first under the point-in-time rules, ranked stocks by the month's change in their call and put implied volatility (An, Ang, Bali and Cakici 2014). No setting came close to qualifying on 2016 to 2020, even before costs. The bar is now 0.000394, set by 127 tests.
- **Realised against implied volatility: qualified, then failed.** Round 64 bought stock futures whose last month moved more than their options implied (Bali and Hovakimian 2009). It earned 15.5% a year beyond the market on 2016 to 2020 and lost 6.1% a year on 2021 to 2026. The bar is now 0.000391, set by 128 tests.
- **Idiosyncratic volatility: qualified, then failed.** Round 65 bought the calmest stock futures and sold the most erratic (Ang et al. 2006): 35.3% a year beyond the market on 2016 to 2020, then −3.6% a year on 2021 to 2026. The bar is now 0.000388, set by 129 tests.
- **Eleven-year fits: the 52-week high makes money out of sample, not enough to pass.** Round 66 extended the stock futures data back to 2010. Of momentum, lottery stocks and the 52-week high, only the last qualified on 2010 to 2020; on 2021 to 2026 it earned 12.7% a year beyond the market (Sharpe 0.55, 5 of 6 years up, p 0.061). The bar is now 0.000379, set by 132 tests.
- **Put skew and futures carry: nothing.** Round 67 fitted both on 2010 to 2020; neither came near qualifying, even before costs. The bar is now 0.000373, set by 134 tests.
- **Put-call ratio and frog in the pan: nothing.** Round 68 fitted both on 2010 to 2020; frog in the pan came closest (t 1.10). The bar is now 0.000368, set by 136 tests.
- **Seasonality and long-term reversal: nothing.** Round 69's seasonality was faint, and long-term losers kept losing (t −3.5 on 2013 to 2020), the opposite of De Bondt and Thaler. The bar is now 0.000362, set by 138 tests.
- **Futures volume shocks and open-interest growth: nothing.** Round 70's best, the volume shock, had a t of 1.64 on 2010 to 2020. The bar is now 0.000357, set by 140 tests.
- **Residual and intermediate momentum: nothing.** Round 71's residual momentum came closest (t 1.77 on 2011 to 2020). The bar is now 0.000352, set by 142 tests.
- **Downside beta and coskewness: nothing.** Round 72 found the shares that fall hardest on the market's down days keep doing worse (t −4.0 on 2011 to 2020), the opposite of the paper. The bar is now 0.000347, set by 144 tests.
- **Basis momentum: nothing.** Round 73's commodity-futures signal had a t of 1.01 at best on Indian stock futures, 2011 to 2020. The bar is now 0.000345, set by 145 tests.
- **Price acceleration and return skewness: nothing.** Neither came near qualifying in round 74. The bar is now 0.000340, set by 147 tests.
- **Futures churn and news-day drift: nothing, and a units mistake caught.** Round 75's churn score mixed contracts with shares in NSE's older files and so measured price level instead; news-day drift had nothing. The bar is now 0.000336, set by 149 tests.
- **Dear against cheap stock futures: the strongest fit yet, then a loss.** Round 76 earned 24.0% a year beyond the market on 2010 to 2020 (t 3.69) and lost 6.2% a year on 2021 to 2026, like the other low-risk rules. The bar is now 0.000333, set by 150 tests.
- **Timing the index from F&O positioning: three more ideas, none qualifies.** Round 77 read Nifty and Bank Nifty's put-call ratio, open-interest build-up and rollover each day from 2010. The best, the put-call ratio, fitted with a t of 1.76. The bar is now 0.000327, set by 153 tests.
- **Short-term reversal in stock futures: two more ideas, none qualifies.** Round 78 bought last week's losers and sold its winners. On 2010 to 2020 the losers kept losing, and trading every week or two cost 10% to 18% a year. The bar is now 0.000323, set by 155 tests.
- **Timing the Nifty from who holds index futures: three more ideas, none qualifies.** Round 79 read NSE's daily FII and client positioning from 2012. Fading clients over 20 days lost 13.6% a year (t −3.78), so the popular reading was backwards. The bar is now 0.000316, set by 158 tests.
- **Following clients' index futures positioning: one more idea, it fails.** Round 80 earned 11.6% a year beyond the market on 2012 to 2020 (t 2.40) and lost 7.0% a year on 2021 to 2026, like the other rules chosen from fit years. The bar is now 0.000314, set by 159 tests.
- **What option trading says about the share: two more ideas, none qualifies.** Round 81 scored stock futures by option trading against share trading and by puts against calls. Neither worked on 2010 to 2020, and heavy put trading was a good sign, not a bad one. The bar is now 0.000311, set by 161 tests.
- **Slow-reacting shares and erratic trading: two more ideas, none qualifies.** Round 82 scored stock futures by price delay and by how erratic their shares' trading was. Neither worked on 2011 to 2020 (best t 0.98). The bar is now 0.000307, set by 163 tests.
- **Shares new to the F&O segment: one more idea, the data cannot test it.** Round 83 meant to sell newly listed stock futures for their first months, but too few shares join each month to hold a book, so its data check failed. The bar is now 0.000305, set by 164 tests.
- **Timing the Nifty with the variance risk premium: one more idea, it does not qualify.** Round 84 went long or short the Nifty on India VIX less realised variance; on 2010 to 2020 it earned 1.0% a year (t 0.20). The bar is now 0.000303, set by 165 tests.
- **Timing the Nifty with its option smile: two more ideas, none qualifies.** Round 85 went long or short the Nifty on its put skew and on its implied volatility term structure; the best setting fitted with a t of 0.91 on 2011 to 2020. The bar is now 0.000299, set by 167 tests.
- **Oil and the dollar as leading signs for the Nifty: two more ideas, none qualifies.** Round 86 sold the Nifty after Brent or the dollar index rose. On 2010 to 2020 that was mostly backwards (the dollar read weekly lost 10.3% a year, t −2.69). The bar is now 0.000296, set by 169 tests.
- **Rollover and build-up in each stock future: two more ideas, none qualifies.** Round 87 ranked stock futures on signed rollover and signed open-interest build-up. Build-up fitted with a t of 1.56 and signed rollover was backwards. The bar is now 0.000292, set by 171 tests.
- **A learned combination of 28 stock-futures scores: one more idea, it does not qualify.** Round 88 refitted ridge regression or boosted trees every month on the previous 36 months. The trees earned 15.6% a year on 2014 to 2020, but most of it came in 2019 and only 3 of 7 years were up (t 1.34). The bar is now 0.000291, set by 172 tests.
- **Last fortnight's winners, held for a month: one more idea, it does not qualify.** Round 89 traded round 78's short continuation once a month to cut costs; the head start faded within the month (t 0.47 at best). The bar is now 0.000289, set by 173 tests.
- **The index futures' premium as a crowding sign: one more idea, it does not qualify.** Round 90 faded a rich Nifty and Bank Nifty futures premium; it earned 4.2% a year on 2011 to 2020 with a t of 0.94. The bar is now 0.000287, set by 174 tests.
- **Timing the Nifty with how closely its stocks move together: one more idea, it does not qualify.** Round 91 went long or short the Nifty on the average correlation of its F&O stocks; read monthly it earned 5.6% a year on 2011 to 2020 with a t of 0.92. The bar is now 0.000286, set by 175 tests.
- **Futures open interest against share trading: one more idea, it does not qualify.** Round 92 bought stock futures with light open interest against their share trading and sold heavy; it made under 1% a year before costs on 2010 to 2020. The bar is now 0.000284, set by 176 tests.
- **Following foreign investors' monthly flows: one more idea, it does not qualify.** Round 93 timed the Nifty with NSDL's monthly FPI equity flows; being long after net buying lost 9.1% a year on 2010 to 2020 (t −1.99). The bar is now 0.000282, set by 177 tests.
- **Timing the Nifty with the world's news about India: two more ideas, none qualifies.** Round 94 read the tone of GDELT's daily news events about India and their share of conflict; after costs every setting lost money on 2014 to 2020. The bar is now 0.000279, set by 179 tests.
- **Timing the Nifty with US Treasury yields: one more idea, it does not qualify.** Round 95 sold the Nifty after the US 10-year yield rose and bought after it fell; both settings lost money on 2010 to 2020 after costs. The bar is now 0.000278, set by 180 tests.
- **Attention on Wikipedia: two more ideas, none qualifies.** Round 96 scored F&O shares by the daily page views of their Wikipedia articles, pulled from Google BigQuery; buying attention shocks lost 13.7% a year on 2016 to 2020 (t −2.18), and buying the least looked-up shares made under 1%. The bar is now 0.000275, set by 182 tests.
- **Company news from GDELT: two more ideas, none qualifies.** Round 97 scored F&O shares by the news GDELT finds about them, queried in Google BigQuery; buying the biggest rise in news tone lost 8.2% a year on 2016 to 2020 (t −2.17), and buying the least covered shares made 4.7% (t 1.00). The bar is now 0.000272, set by 184 tests.
- **Fading retail enthusiasm: one more idea, it does not qualify.** Round 98 averaged three measures of how keen people were on a share (overnight moves, Wikipedia attention shocks and rising news tone) and sold the keenest; even on the fit years its parts were chosen from, it made 7.7% to 8.8% a year with t at most 1.03. The bar is now 0.000270, set by 185 tests.
- **Big moves with and without news: one more idea, it does not qualify.** Round 99 bought last month's winners that had news and losers that had none, and sold the rest of the big movers (Chan 2003), with GDELT's company news; it lost 4.6% to 7.9% a year on 2016 to 2020. The bar is now 0.000269, set by 186 tests.
- **Selling options on shares in the news: one more idea, it does not qualify.** Round 100 sold delta-hedged straddles on the shares whose Wikipedia attention jumped most; before costs it made 13.0% a year on 2016 to 2020 (t 4.47, every year up), but after round 12's costs only 3.8% (t 1.40). The bar is now 0.000267, set by 187 tests.
- **Business-group spillovers: one more idea, it does not qualify.** Round 101 bought the shares whose business-group siblings (Tata, Birla, Bajaj, Adani and 16 others) had risen most over the last month; it made 2.4% a year on 2016 to 2020 (t 0.18). The bar is now 0.000266, set by 188 tests.
- **The slope of stock option volatility: one more idea, its data check failed.** Round 102 planned to score shares by far-month less near-month implied volatility (Vasquez 2017), but far-month stock options almost never trade at the money on expiry days, so a median of 1 share a month could be scored and nothing was fitted. The bar is now 0.000265, set by 189 tests.
- **High dividend yield: one more idea, lost in the fit.** Round 103 bought the F&O shares with the most dividends paid over the last year for their price and sold those with the least, from Yahoo's dividends and closes. In the fit years high payers trailed low payers by 5.1% to 6.7% a year before costs (t −0.79 and −0.85), up in 1 year of 5, so nothing was tested. The bar is now 0.000263, set by 190 tests.
- **Shares linked in the news: one more idea, lost in the fit.** Round 104 linked F&O shares named in the same GDELT news articles over the last year and bought the shares whose linked shares had risen most in the last 20 days. In the fit years it lost 2.2% to 7.8% a year before costs, up in at most 1 year of 5, so nothing was tested. The bar is now 0.000262, set by 191 tests.
- **Selling index straddles overnight: one more idea, costs take it.** Round 105 sold the nearest at-the-money Nifty or Bank Nifty straddle at each close, delta-hedged, and bought it back at the next open. Before costs it earned 3.1% and 3.4% a year on the future's value (t 1.92 and 1.93, up in 4 of 5 fit years), but two round trips of options a day cost more than that, and after costs both lost about 9% a year, so nothing was tested. The bar is now 0.000260, set by 192 tests.
- **Selling index straddles over weekends: one more idea, no premium there.** Round 106, chosen after round 105, held round 105's overnight straddle only over weekends and holidays, which trades a fifth as often. Before costs it earned 0.2% and −0.4% a year, so the overnight premium round 105 found comes from ordinary weeknights, and after costs both lost; nothing was tested. The bar is now 0.000259, set by 193 tests.
- **Uncertainty about a share's volatility: one more idea, too weak.** Round 107 bought the F&O shares whose at-the-money implied volatility moved least from day to day, for its level, over the last 20 trading days and sold those whose moved most (Baltussen and others 2018). In the fit years it made −0.7% and 3.2% a year after costs (t −0.07 and 0.46), so nothing was tested. The bar is now 0.000258, set by 194 tests.
- **Dividend growth: one more idea, too weak.** Round 108 bought the F&O shares whose dividends over the last year grew most against the year before and sold those that cut most, from round 103's Yahoo files. In the fit years it made 4.6% and 0.4% a year after costs (t 0.59 and 0.09), so nothing was tested. The bar is now 0.000256, set by 195 tests.
- **Selling out-of-the-money stock strangles: one more idea, costs take it.** Round 109 sold delta-hedged strangles (the call near 105% and the put near 95% of the future) on the 20 or 50 shares with the most option open interest each month. Before costs it made 13.2% and 11.4% a year beyond the market (t 2.91 and 3.16, up in all 5 fit years), but after round 12's option costs only 3.7% and 3.5% (t 0.85 and 1.02), so nothing was tested. The bar is now 0.000255, set by 196 tests.
- **Credit-rating news: one more idea, not steady enough.** Round 110 scored F&O shares by the tone of GDELT news naming the company and a rating agency in the last 30 days, buying the 5 with the most positive rating news and selling the 5 with the most negative. In the fit years it made 12.4% a year after costs and was up in 4 of 5, but with a Newey-West t of 1.00, so nothing was tested. The 10-a-side setting was dropped at the data check. The bar is now 0.000254, set by 197 tests.
- **News with regulators and investigators: one more idea, nothing there.** Round 111 sold the F&O shares whose GDELT news in the last 30 days most often also named SEBI, the RBI, the Enforcement Directorate, the CBI or similar bodies, and bought those whose news least often did. In the fit years it lost 1.5% and 2.8% a year after costs (t −0.22 and −0.49), so nothing was tested. The bar is now 0.000253, set by 198 tests.
- **Speculative call buying: qualified in the fit, failed the test.** Round 112 sold the F&O shares whose option trading on each monthly expiry day was most concentrated in calls at least 5% out of the money, and bought those where it was least. It qualified in the fit years (20 a side: 17.6% a year after costs, t 2.16, 4 of 5 years up), and the frozen rule then lost 3.0% a year in the test years 2021 to November 2026 (p 0.73). The bar is now 0.000251, set by 199 tests.
- **Implied volatility against its own year: one more idea, its data check failed.** Round 113 planned to rank each share's at-the-money implied volatility within its own past 250 trading days, but round 107's daily volatility starts in May 2016, so the first 12 of 54 fit months had no year of history and both settings failed the data check. Nothing was fitted. The bar is now 0.00025, set by 200 tests.
- **Selling index straddles at the open of expiry day: one more idea, too weak.** Round 114, chosen after rounds 51 and 105, sold the at-the-money Nifty or Bank Nifty straddle at the open of each expiry day and let it settle against the index's close. After costs it made 2.2% and 3.6% a year on the future's value, with Newey-West t of 1.19 and 1.02, so nothing was tested. A first run settled weekly expiries against the next month's future, whose close sits above the index, and overstated the result (t 1.81 and 1.92); see round 115. The bar is now 0.000249, set by 201 tests.
- **Expiry-day straddles on both indexes together: a false pass, caught and corrected.** Round 115, chosen after round 114, held round 114's expiry-day straddles on the Nifty and Bank Nifty in one book. Its first run qualified (t 2.01) and then passed its test with 5.5% a year in 2021 to 2026 (p 0.00000003), but that run settled weekly expiries against the next month's future rather than the index. Settled correctly against the index close, the book makes 2.9% a year in the fit (t 1.15) and does not qualify, so nothing counts as tested. The bar is now 0.000248, set by 202 tests.
- **Physical momentum: one more idea, from arXiv, too weak.** Round 116 scored F&O shares by the mean of their last six 21-day log returns weighted by how little they traded in each block (Choi 2014; arXiv 2302.13245 found it profitable on NSE 500 shares). In the fit years it made 3.6% and 7.7% a year after costs (t 0.26 and 0.77), so nothing was tested. The bar is now 0.000246, set by 203 tests.
- **News network degree: one more idea, from arXiv, lost in the fit.** Round 117 bought the F&O shares named alongside the most other F&O companies in GDELT news in the last month and sold those with the fewest (Hu and Härdle, arXiv 2108.05721, found high-degree S&P 500 stocks earned more). In the fit years it lost 5.1% and 8.1% a year after costs (t −0.73 and −2.20), so nothing was tested. The bar is now 0.000245, set by 204 tests.
- **Fading joint news coverage: one more idea, chosen after round 117, nothing there.** Round 118 took the other side of round 117, as Guo, Peng and Tao (arXiv 1703.02715) predict: buy the shares named with the fewest other F&O companies in last month's news, sell those named with the most. After costs it made −2.6% and 1.0% a year in the fit (t −0.41 and 0.29), so both sides of the score lose to costs and nothing was tested. The bar is now 0.000244, set by 205 tests.
- **Short index strangles in the last three days: qualified, made money in every test year, still short of the bar.** Round 119 sold the Nifty or Bank Nifty call and put about 2% or 3% from the future three trading days before each expiry and let them settle against the index (from Angarkhe 2026's finding that the premium sits in the wings). Bank Nifty qualified in the fit; the frozen 2% rule made 6.4% a year on the future's value after costs in the test years 2021 to November 2026, up in all 6 years, with p 0.0023, well short of the 0.000243 the 206 tests require.
- **Promoter deals and buybacks in the news: three more ideas, one qualified and then reversed.** NSE and BSE's own disclosure files can't be downloaded here, so round 120 read promoter buying, buybacks and promoter selling or pledging from the web addresses of GDELT news articles. Promoter buying was too rare to fit. Selling the stock futures of shares with promoter-selling or pledge news in the last 60 days qualified on 2016 to 2020 (14.9% a year beyond the market, t 2.24), then lost 14.9% a year on 2021 to 2026 (p 0.99). The bar is now 0.000239, set by 209 tests.
- **Buying after a large one-month fall: one more idea, it lost.** A 2022 study of Nifty 50 shares found that a fall of 20% in a month was followed by gains over the next six months. Round 121 bought the stock futures that fell 20% or more in a monthly period and held them for six periods; on 2016 to 2020 it lost 19.4% a year beyond the market (t −1.53), so nothing was tested. The bar is now 0.000238, set by 210 tests.
- **Who holds index options: two more ideas, positive but too weak.** Round 122 read the index option columns of NSE's participant files, which no round had used, and timed the Nifty future with FIIs' bullish share of index options, and with clients' read the other way. All 8 settings made money on 2016 to 2020 (1.7% to 19.1% a year beyond the market), but the best Newey-West t was 1.66, so nothing was tested. The bar is now 0.000236, set by 212 tests.
- **Option momentum, the selling side: one more idea, costs took it.** Heston, Jones, Khorram, Li and Mo (2023) found that US straddles whose buyers did badly over the past year keep doing badly. Round 123 sold round 12's hedged straddles on the 10 or 20 Indian stocks whose straddles had lost buyers the most. Before costs it earned 12.8% a year beyond the market on 2017 to 2020 (t 2.40); after round 12's costs it kept 1.0% (t 0.17), so nothing was tested. The bar is now 0.000235, set by 213 tests.
- **Cash-and-carry on the dearest futures: one more idea, a real premium that costs swallow.** Round 124 bought the shares and sold the futures of the 10 or 20 stocks whose futures were dearest against their shares, holding to expiry, and judged the trade against the same trade on every stock. Before costs it beat the market's carry by 3.8% a year on 2016 to 2020 with a t of 12.0, every year; but buying shares, selling futures and the delivery tax cost 0.43% a month, and after costs it trailed by 1.3% a year. Nothing was tested. The bar is now 0.000234, set by 214 tests.
- **The dearest futures' carry with the shares kept: one more idea, turnover too high.** Round 125 ran round 124's trade the way arbitrage desks do, keeping the shares and rolling the futures the day before each expiry, and selling shares only when a name dropped out. Before costs it beat the market's carry by 3.7% to 4.4% a year (t 9 to 12), but 60% to 77% of names changed every month, so after costs it trailed by 0.8% to 2.0% a year. Nothing was tested. The bar is now 0.000233, set by 215 tests.
- **Stocks on the edge of the market's network: one more idea, data check failed.** Round 126 meant to buy the stock futures least correlated with the rest and sell the most correlated (Pozzi, Di Matteo and Aste 2013, arXiv 1306.0456), but its 250-day window needs history from before May 2016, which this machine no longer has, so 11 of 54 fit periods had no scores and nothing was fitted. The bar is now 0.000231, set by 216 tests.
- **Order wins in the news: one more idea, it lost.** Round 127 bought the stock futures of companies whose news in the last 30 or 60 days reported an order or contract win, read from the articles' web addresses in GDELT. It lost 9.5% and 11.0% a year beyond the market on 2016 to 2020 (t −0.88 and −1.22), so nothing was tested. The bar is now 0.000230, set by 217 tests.
- **Brokers' upgrades and downgrades: one more idea, data check failed.** Round 128 meant to buy the stock futures of companies upgraded by brokers in the news and sell those downgraded (Womack 1996), read from GDELT articles' web addresses, but only 74% of fit periods had 3 or more downgraded shares and 3 upgraded ones over 60 days, against the 90% the plan needed, so nothing was fitted. The bar is now 0.000229, set by 218 tests.
- **Buying after brokers' upgrades: one more idea, it lost.** Round 128's downgrades were too few, but upgrades were plentiful, so round 129 bought only the stock futures of companies upgraded in the news in the last 30 or 60 days. It lost 5.0% and 10.5% a year beyond the market on 2016 to 2020 (t −0.63 and −1.60), so nothing was tested. The bar is now 0.000228, set by 219 tests.
- **Bonus issues and stock splits: one more idea, data check failed.** Round 130 meant to buy the stock futures of companies with a bonus issue or a split in the news (Ikenberry, Rankine and Stice 1996), read from GDELT articles' web addresses, but only 76% of fit periods had 3 or more such shares over 60 days, against the 90% the plan needed, so nothing was fitted. The bar is now 0.000227, set by 220 tests.
- **The overnight tug of war: one more idea, no pass.** Round 131 bought the stock futures whose shares most often rose overnight and then fell during the day in the past month, measured against their own past year, and sold those that did so least (Akbas, Boehmer, Jiang and Koch 2022), using the opens in NSE's share files. Neither setting qualified on 2016 to 2020: 2.7% and 1.8% a year beyond the market (Newey-West t 0.34 and 0.32), 6.6% and 5.7% before costs. Nothing was tested. The bar is now 0.000226, set by 221 tests.
- **Rising against falling average trade size: one more idea, no pass.** Round 132 bought the stock futures whose shares' average trade size (rupees over number of trades) rose most over the last month against the year before, and sold those where it fell most, reading a falling trade size as a rush of small retail tickets (after Barber, Odean and Zhu 2009 and Barber, Huang, Odean and Schwarz 2022). It lost 8.0% and 4.8% a year beyond the market on 2016 to 2020 (Newey-West t −1.16 and −0.72), up in 1 year of 5. Nothing was tested. The bar is now 0.000225, set by 222 tests.
- **The trend factor: one more idea, no pass.** Round 133 scored stock futures by Han, Zhou and Zhu's (2016) trend forecast, eleven moving averages of the share price from 3 to 1,000 days weighted by the last year's cross-sectional slopes, and bought the highest and sold the lowest. It lost 9.9% and 7.1% a year beyond the market on 2016 to 2020 (Newey-West t −0.76), and 6.1% and 3.3% before costs. Nothing was tested. The bar is now 0.000224, set by 223 tests.
- **Reversal among drifting shares: one more idea, data check failed.** Round 134 meant to buy last month's losers and sell its winners among stock futures whose shares rose on more than 60% of the last 63 days (after Singha 2025, arXiv 2511.12490, whose claimed Sharpe ratio of 13 is not credible), but a median of only 7.5 shares met the drift test in a fit period, against the 20 the plan needed, so nothing was fitted. The bar is now 0.000223, set by 224 tests.
- **Nifty ETFs bought at a discount: one more idea, data check failed.** Round 135 meant to buy Nifty ETFs that closed unusually cheap against the index and sell Nifty futures against them (after Petajisto 2017), finding the ETFs from their own returns rather than a typed list. On 2010 to 2020 a security met the plan's tracking test (a 60-day correlation of at least 0.99 with the Nifty, a slope of 0.95 to 1.05 and Rs 50 lakh a day traded) on only 1.2% of days, so nothing was fitted. The bar is now 0.000222, set by 225 tests.
- **Call against put open-interest growth: qualified on the fit, failed the test.** Round 136 bought the stock futures whose next-month call open interest grew fastest against their put open interest over the 5 days to each expiry, and sold the reverse (Fodor, Krieger and Doran 2011). With 20 a side it qualified on 2016 to 2020 (5.2% a year beyond the market, t 2.22) and on 2021 to November 2026 earned 5.5% a year (Sharpe 0.62, p 0.062), up in 4 of 6 years, far from the bar of 0.000221. It held up out of sample, and 2024 on was strong (11.7% a year), but at twice the costs it kept 1.6%. The bar is now 0.000221, set by 226 tests.
- **Selling new stock-futures entrants: one more idea, data check failed.** Round 137 meant to sell the futures of shares newly added to NSE's F&O segment, which can be sold short for the first time (after Miller 1977 and Chang, Cheng and Yu 2007), finding entries in the F&O files themselves and dropping renames by ISIN. NSE adds shares in a few batches (44 entries in 2016 and 2017, 6 in 2020, none in 2018 and 2019), so only a third of fit periods had 3 recent entrants and nothing was fitted. The bar is now 0.000220, set by 227 tests.
- **Timing the Nifty with tail risk: one more idea, the wrong way round.** Round 138 held Nifty futures when the month's tail risk, the Hill estimator of the left tail of all NSE shares' daily returns (Kelly and Jiang 2014), was above its past median, and stayed flat or went short otherwise. On 2010 to 2020 it lost 8.3% and 16.9% a year beyond the market (Newey-West t −3.29 and −3.32), up in 2 of 11 years: in India, high tail risk was followed by lower returns, not higher. Nothing was tested. The bar is now 0.000219, set by 228 tests.
- **The Nifty after low tail risk: chosen from round 138's fit, failed the test.** Round 139 reversed round 138: long Nifty futures after months with a thin left tail across NSE shares, flat after fat ones. Its fit was round 138's mirror (7.4% a year beyond the market, t 2.92), and on 2021 to November 2026 it earned 4.6% a year (Sharpe 0.61, p 0.10), up in only 3 of 6 years. The bar is now 0.000218, set by 229 tests.
- **Option-active stock futures in the expiry week: one more idea, strongly the wrong way round.** Round 140 bought, for the 5 trading days up to each monthly expiry, the stock futures with the most option open interest against their futures open interest and sold those with the least (after Stivers and Sun 2013). On 2016 to 2020 it lost 16.7% and 12.3% a year beyond the market (Newey-West t −3.64 and −3.98), down in every year, and 12.9% and 8.4% before costs. Nothing was tested. The bar is now 0.000217, set by 230 tests.
- **Selling option-active stock futures in the expiry week: chosen from round 140's fit, just short of qualifying.** Round 141 reversed round 140 (and followed Hess 1982): over the 5 trading days to each monthly expiry, buy the stock futures with the least option open interest against futures open interest and sell the most. On 2016 to 2020 it earned 9.0% and 4.6% a year beyond the market after costs (Newey-West t 1.96 and 1.48), up in 3 and 2 of 5 years, so neither setting qualified and nothing was tested. The bar is now 0.000216, set by 231 tests.
- **Option-active stock futures in the week after expiry: one more idea, no rebound.** Round 142 bought, for the 5 trading days after each monthly expiry, the stock futures with the most next-month option open interest against futures open interest and sold the least, expecting Hess's (1982) recovery after the expiry week. On 2016 to 2020 it lost 6.0% and 4.6% a year beyond the market (Newey-West t −1.80 and −1.57), and 2.1% and 0.7% before costs. Nothing was tested. The bar is now 0.000216, set by 232 tests.
- **Option-quiet against option-active stock futures, held all month: chosen from rounds 140 to 142's fits, failed the test.** Round 143 bought the stock futures with the least next-month option open interest against futures open interest and sold the most, on round 10's monthly book. On 2016 to 2020 it earned 16.3% a year beyond the market with 10 a side (t 2.68), and on 2021 to November 2026 it lost 1.8% a year (p 0.61), losing 11.6% a year in 2021 to 2023. The bar is now 0.000215, set by 233 tests.
- **The tone of quarterly-results news: one more idea, no pass.** Round 144 bought the stock futures whose quarterly-results news over the last 90 days had the most positive GDELT tone and sold the most negative, as a stand-in for earnings surprises (after Tetlock, Saar-Tsechansky and Macskassy 2008). With 10 a side it earned 2.6% a year beyond the market on 2016 to 2020 (Newey-West t 0.40), 6.3% before costs; 20 a side never had the 80 scored shares it needed. Nothing was tested. The bar is now 0.000214, set by 234 tests.
- **Drift after the price reaction to results: one more idea, data check failed.** Round 145 meant to buy the stock futures whose shares rose most against the Nifty in the days around their latest quarterly results, dated from bursts of GDELT results news, and sell those that fell most (after Brandt, Kishore, Santa-Clara and Venkatachalam 2008). Between results seasons too few stocks had results in the last 60 days: 11 of 54 fit periods had fewer than 40 scored, against 5 allowed, so nothing was fitted. The bar is now 0.000213, set by 235 tests.
- **Peer momentum from return-based industries: one more idea, no pass.** Round 146 grouped stock-futures stocks into 20 industries learned from their daily returns and bought those whose peers had risen most over six months, leaving the stock itself out (after Moskowitz and Grinblatt 1999). On 2016 to 2020 it earned 3.2% and 4.5% a year beyond the market (Newey-West t 0.43 and 0.73), 7.1% and 8.4% before costs. Nothing was tested. The bar is now 0.000212, set by 236 tests.
- **Following proprietary desks in index futures: one more idea, no pass.** Round 147 went long Nifty futures when proprietary desks' long share of index futures was above its median of the past year and short below, after SEBI's studies found that prop desks earn in derivatives. On April 2013 to 2020 it lost 7.4% a year beyond the market reading every 5 days (Newey-West t −1.93) and 0.2% reading every 20 days. Nothing was tested. The bar is now 0.000211, set by 237 tests.
- **Continuing overreaction: one more idea, no pass.** Round 148 scored stock futures by Byun, Lim and Yun's (2016) continuing overreaction, the signs of the past year's monthly returns weighted by trading and by recency, and bought the highest. On 2016 to 2020 it earned 6.0% and 8.4% a year beyond the market (Newey-West t 0.55 and 0.99), 9.9% and 12.3% before costs. Nothing was tested. The bar is now 0.000210, set by 238 tests.
- **Closes below the day's midpoint: one more idea, it lost.** Round 149 bought stock futures whose shares had kept closing below the middle of the day's high-low range over the past month and sold those that closed above it, after Johnston (2019). On 2016 to 2020 it lost 23.8% and 11.1% a year beyond the market (Newey-West t −1.47 and −1.04), and 20.0% and 7.3% before costs, so nothing was tested. The bar is now 0.000209, set by 239 tests.
- **Sensitivity to India VIX: one more idea, nothing there.** Round 150 bought the stock futures whose shares rose least when India VIX rose and sold those that rose most, after Ang, Hodrick, Xing and Zhang (2006). On 2016 to 2020 the four settings made between 0.9% and −7.8% a year beyond the market (Newey-West t 0.08 to −1.20), so nothing was tested. The bar is now 0.000208, set by 240 tests.
- **Salience theory: one more idea, nothing there.** Round 151 sold the stock futures whose standout days over the past month had been gains and bought those whose standout days had been losses, after Cosemans and Frehen (2021). On 2016 to 2020 it lost 1.9% and 6.9% a year beyond the market (Newey-West t −0.27 and −1.15), so nothing was tested. The bar is now 0.000207, set by 241 tests.
- **Timing the Nifty with return dispersion: one more idea, nothing there.** Round 152 held the Nifty future while the spread of NSE shares' monthly returns was below its usual level and stood aside or went short when it was above, after Maio (2016). On 2010 to 2020 it lost 1.0% and 2.1% a year beyond the market (Newey-West t −0.43 and −0.42), so nothing was tested. The bar is now 0.000207, set by 242 tests.
- **Timing the Nifty with the 52-week and record highs: one more idea, positive but too weak.** Round 153 held the Nifty future when the Sensex was near its 52-week high but well below its record, and stood aside or went short otherwise, after Li and Yu (2012). On 2010 to 2020 it made 2.7% and 5.0% a year beyond the market (Newey-West t 1.41 and 1.28), short of the t of 2 needed to qualify, so nothing was tested. The bar is now 0.000206, set by 243 tests.
- **The busy month a year ago: one more idea, nothing there.** Round 154 bought the stock futures whose shares had traded most heavily, a year earlier, in the weeks that line up with the coming month, a stand-in for a results month after Frazzini and Lamont (2007). On 2016 to 2020 it lost 3.3% and 1.6% a year beyond the market (Newey-West t −0.43 and −0.21), so nothing was tested. The bar is now 0.000205, set by 244 tests.
- **Liquidity risk: one more idea, strongly the wrong way.** Round 155 bought the stock futures whose shares fell most when the market's liquidity dried up and sold those that held up, after Acharya and Pedersen (2005). On 2016 to 2020 it lost 33.1% and 23.6% a year beyond the market (Newey-West t −3.25 and −3.14), down in every year, so nothing was tested. The bar is now 0.000204, set by 245 tests.
- **Shares that hold up when liquidity dries up: qualified on the fit, failed the test.** Round 156, chosen from round 155's fit, reversed its rule. On 2016 to 2020 it made 25.4% a year beyond the market with 10 a side (Newey-West t 2.49), and that setting was frozen. On January 2021 to November 2026 it lost 5.0% a year (p 0.77), up in 2 of 6 years, so it fails. The bar is now 0.000203, set by 246 tests.
- **Late-day price pressure: one more idea, nothing there.** Round 157 sold the stock futures whose shares' last trades had kept ending above NSE's official close (the average of the last 30 minutes) over the past month and bought those that ended below it, after Carhart, Kaniel, Musto and Reed (2002). On 2016 to 2020 it made 3.0% and −3.1% a year beyond the market (Newey-West t 0.39 and −0.50), so nothing was tested. The bar is now 0.000202, set by 247 tests.
- **The trend in trading activity: one more idea, nothing there.** Round 158 bought the stock futures whose shares' number of trades had fallen most over the last three months against the last year and sold those where it had risen most, after Haugen and Baker (1996). On 2016 to 2020 it made 1.4% and 3.9% a year beyond the market (Newey-West t 0.15 and 0.53), so nothing was tested. The bar is now 0.000202, set by 248 tests.
- **Slow reaction to the rupee: one more idea, nothing there.** Round 159 bought the stock futures whose measured exposure to the dollar-rupee rate said the past month's rupee move should have helped them and sold those it should have hurt, after Bartov and Bodnar (1994). On 2016 to 2020 it lost 10.1% and 5.8% a year beyond the market (Newey-West t −1.12 and −1.01), so nothing was tested. The bar is now 0.000201, set by 249 tests.
- **Continuing overreaction in the 200 most traded shares: one more idea, no pass.** Round 160 ran round 148's score on round 8's book of the 200 most traded NSE shares, bought against a short in the Nifty, fitted on eleven years. On 2010 to 2020 it made 2.8% and −1.8% a year beyond the market (Newey-West t 0.73 and −0.51), so nothing was tested. The bar is now 0.000200, set by 250 tests.
- **Drift after the biggest trading day: one more idea, strongly the wrong way.** Round 161 dated each share's latest news from its heaviest trading day of the last three months and bought the 200 most traded NSE shares whose price rose most against the Nifty around that day, after Brandt and others (2008). On 2010 to 2020 it lost 16.3% and 11.1% a year beyond the market (Newey-West t −3.23 and −2.84), so nothing was tested. The bar is now 0.000199, set by 251 tests.
- **Buying the biggest falls on heavy trading: chosen from round 161's fit, it lost too.** Round 162 bought the 200 most traded NSE shares that fell most against the Nifty around their heaviest trading day. On 2010 to 2020 it lost 10.2% a year beyond the market with either 20 or 40 shares (Newey-West t −2.51 and −2.92), so nothing was tested. The bar is now 0.000198, set by 252 tests.
- **Selling stock futures after a day of very heavy trading: chosen from rounds 161 and 162's fits, no pass.** Round 163 sold the stock futures whose shares had the heaviest trading day against their usual level in the last three months and bought Nifty futures. On 2016 to 2020 it made 8.6% and 2.0% a year beyond the market (Newey-West t 0.93 and 0.28), so nothing was tested. The bar is now 0.000198, set by 253 tests.
- **Buying shares with no day of heavy trading: chosen from rounds 161 and 162's fits, it lost.** Round 164 bought the 200 most traded NSE shares whose busiest day of the last three months was the least out of the ordinary. On 2010 to 2020 it lost 10.1% and 9.8% a year beyond the market (Newey-West t −2.30 and −2.55), so nothing was tested; the whole 200-share basket lost 7.1% a year after costs on those years. The bar is now 0.000197, set by 254 tests.
- **Timing the Nifty with policy uncertainty in the news: one more idea, nothing there.** Round 165 held the Nifty future after months when an unusually large share of GDELT's India articles carried economic policy uncertainty themes, after Brogaard and Detzel (2015). On 2017 to 2020 it lost 1.3% and 0.7% a year beyond the market (Newey-West t −0.58 and −0.19), so nothing was tested. The bar is now 0.000196, set by 255 tests.
- **Selling stock futures after a jump on heavy trading: qualified on the fit, failed the test.** Round 166, chosen from rounds 161 and 164's fits, sold the stock futures whose shares jumped most against the Nifty around their heaviest trading day and bought Nifty futures. On 2016 to 2020 it made 17.7% a year beyond the market with 10 sold (Newey-West t 2.09), and that setting was frozen. On January 2021 to November 2026 it lost 12.3% a year (p 0.98), up in 2 of 6 years, so it fails. The bar is now 0.000195, set by 256 tests.
- **Closes above the day's midpoint, ranked against beta: chosen from round 149's fit, no pass.** Round 167 reversed round 149's score and ranked it against each stock's beta, so the book would not be a bet on low-beta shares like the three rounds that qualified and then failed. On 2016 to 2020 it made 10.1% and −2.4% a year beyond the market (Newey-West t 0.71 and −0.24), so nothing was tested. The bar is now 0.000195, set by 257 tests.
- **Return kurtosis: one more idea, nothing there.** Round 168 bought the stock futures whose shares' daily returns over the last quarter had the fattest tails and sold the thinnest, after Amaya, Christoffersen, Jacobs and Vasquez (2015). On 2016 to 2020 it lost 9.7% and 6.5% a year beyond the market (Newey-West t −0.98 and −0.75), so nothing was tested. The bar is now 0.000194, set by 258 tests.
- **The call-put information ratio: one more idea, no pass.** Round 169 bought the stock futures whose next-month calls held the largest share of money in out-of-the-money options against puts, after Hilliard, Hilliard and Wu (2025), and sold the smallest. On 2016 to 2020 it made 9.2% and −3.5% a year beyond the market (Newey-West t 1.06 and −0.57), so nothing was tested. The bar is now 0.000193, set by 259 tests.
- **Four weak fit-year signals combined: just short of qualifying.** Round 170 averaged the ranks of rounds 146, 148, 158 and 169's stock-futures scores, chosen because each pointed its paper's way on 2016 to 2020. On those years it made 21.7% and 15.4% a year beyond the market (Newey-West t 1.99 and 1.87), just below the t of 2 needed to qualify, so nothing was tested. The bar is now 0.000192, set by 260 tests.
- **The four weak signals combined, ranked against beta: most of round 170's fit was beta.** Round 171 kept round 170's combined score but used only the part each stock's beta does not explain. On 2016 to 2020 it made 5.3% and 1.6% a year beyond the market (Newey-West t 0.59 and 0.25), against 21.7% and 15.4% before the beta was taken out, so nothing was tested. The bar is now 0.000192, set by 261 tests.
- **Momentum ranked against beta: one more idea, no pass.** Round 172 ranked 12-1 month momentum against each stock's beta, so winners and losers had the same measured beta (after Grundy and Martin 2001). On 2016 to 2020 it made 17.6% and 13.5% a year beyond the market (Newey-West t 1.14 and 1.32), so nothing was tested. The bar is now 0.000191, set by 262 tests.
- **Momentum in a book with equal betas on both sides: chosen from round 172's fit, no pass.** Round 173 bought the stock futures with the best 12-1 month momentum and sold the worst, sizing the two sides so that each started the month with the same beta. On 2016 to 2020 it made 11.2% and 9.9% a year beyond the market (Newey-West t 0.68 and 1.03), so nothing was tested. The bar is now 0.000190, set by 263 tests.
- **Reversal within return-based industries: one more idea, nothing there.** Round 174 bought the stock futures that lagged their return-based industry most over the last month and sold those that ran furthest ahead, after Hameed and Mian (2015). On 2016 to 2020 it lost 3.0% and 4.0% a year beyond the market (Newey-West t −0.37 and −0.70), so nothing was tested. The bar is now 0.000189, set by 264 tests.
- **Timing the Nifty with the market's delivery share: one more idea, nothing there.** Round 175 held the Nifty future after months when more of NSE's traded quantity than usual was taken for delivery rather than squared off within the day, and stood aside or went short otherwise. On 2010 to 2020 it lost 1.4% and 2.8% a year beyond the market (Newey-West t −0.47 and −0.49), so nothing was tested. The bar is now 0.000189, set by 265 tests.
- **Timing the Nifty with market turnover: one more idea, nothing there.** Round 176 held the Nifty future after months when NSE's share turnover was below its level of the previous two years and stood aside or went short otherwise, after Baker and Stein (2004). On 2010 to 2020 it lost 1.0% and 2.5% a year beyond the market (Newey-West t −0.50 and −0.59), so nothing was tested. The bar is now 0.000188, set by 266 tests.
- **Timing the Nifty with average skewness: one more idea, nothing there.** Round 177 held the Nifty future after months when NSE shares' average skewness was below its usual level, and stood aside or went short otherwise, after Jondeau, Zhang and Zhu (2019). On 2010 to 2020 it lost 0.8% and 1.7% a year beyond the market (Newey-West t −0.35 and −0.38), so nothing was tested. The bar is now 0.000187, set by 267 tests.
- **Timing the Nifty with average stock variance: one more idea, nothing there.** Round 178 held the Nifty future after months when NSE shares' average variance was above its usual level, and stood aside or went short otherwise, after Goyal and Santa-Clara (2003). On 2010 to 2020 it lost 0.5% and 1.2% a year beyond the market (Newey-West t −0.22 and −0.27), so nothing was tested. The bar is now 0.000187, set by 268 tests.
- **Daytime reversal: one more idea, nothing there.** Round 179 bought the stock futures whose shares had fallen most between each day's open and close over the past month and sold those that rose most, after Lou, Polk and Skouras (2019). On 2016 to 2020 it lost 10.6% and 5.8% a year beyond the market (Newey-West t −1.02 and −0.65), so nothing was tested. The bar is now 0.000186, set by 269 tests.
- **Timing the Nifty with its overnight returns: one more idea, the wrong way round.** Round 180 held the Nifty future after months in which it had gained less than usual between closes and the next opens, a sign of weak retail mood, and stood aside or went short otherwise, after Aboody, Even-Tov, Lehavy and Trueman (2018). On 2013 to 2020 it lost 5.1% and 10.4% a year beyond the market (Newey-West t −1.72 and −1.75), up in 1 of 8 years, so nothing was tested. The bar is now 0.000185, set by 270 tests.
- **Following domestic institutions in index futures: qualified on the fit, failed the test.** Round 181 went long the Nifty future when DIIs' net index futures position was above its median of the past year and short otherwise. Read every 20 days, it made 15.0% a year beyond the market on 2013 to 2020 (Newey-West t 2.36), and that setting was frozen. On January 2021 to November 2026 it made 1.0% a year (p 0.43), up in 3 of 6 years, so it fails. The bar is now 0.000185, set by 271 tests.
- **Foreign investors' stock futures positions: no edge.** Round 182 went long the Nifty future when FIIs' long share of stock futures was above its median of the past year and short otherwise. On 2013 to 2020 it lost 5.9% a year read every 5 days and 9.6% read every 20 days beyond the market (Newey-West t −1.13 and −1.77), so nothing was frozen and the test years were not run. The bar is now 0.000184, set by 272 tests.
- **Following foreign investors' daily flows: it lost.** Round 183 went long the Nifty future when the sum of FPIs' last five reported daily net equity flows (NSDL) was above its median of the past year and short otherwise. On 2011 to 2020 it lost 7.5% a year read daily and 10.0% read weekly beyond the market (Newey-West t −2.15 and −2.66), so nothing was tested. The bar is now 0.000183, set by 273 tests.
- **Buying the tax year's losers in April: no rebound.** Round 184 bought the 20 or 40 shares among the 200 most traded that fell most over India's tax year, at the close after March's last trading day, against a Nifty futures short, and sold them at April's last close. On 2010 to 2020 the book lost 1.0% and 0.6% a year beyond the market (Newey-West t −0.53 and −0.40), with no April rebound on average, so nothing was tested. The bar is now 0.000182, set by 274 tests.
- **Shares locked at their upper price limit: data check failed.** Round 185 meant to buy liquid NSE shares after a close locked at the top of their daily price band (delayed price discovery), hedged with Nifty futures. Only 89.4% of fit months had the 10 purchases the plan needed, against 90%, so nothing was fitted. The bar is now 0.000182, set by 275 tests.
- **Locked upper closes: a strong reversal that cannot be traded.** Round 186 ran round 185's rule with its data check set at 5 purchases a month. Liquid NSE shares bought after a close locked at the top of their price band fell back: the average purchase lost 1.2% over 5 days before costs, and the book was down in every fit year from 2010 to 2020 (Newey-West t −11.6). Nothing qualified, and these shares have no futures, so the fall cannot be sold. The bar is now 0.000181, set by 276 tests.
- **Buying after a locked lower close: data check failed.** Round 187 meant to buy liquid NSE shares after a close locked at the bottom of their price band, the tradable mirror of round 186's fall. Only 88.6% of fit months had the 5 purchases the plan needed, against 90%, so nothing was fitted. The bar is now 0.000181, set by 277 tests.
- **A learned map from last month's daily returns: not enough.** Round 188 learned weights over each share's last 21 daily returns, sorted by size, from monthly regressions on round 8's universe since 2008, point in time (after Cakici et al. 2026), and used them to rank stock futures. On 2016 to 2020 it made 18.6% and 14.5% a year beyond the market with 10 and 20 a side (Newey-West t 1.23 and 1.50), with a beta near −0.7, so nothing was tested. The bar is now 0.000180, set by 278 tests.
- **Locked upper closes as a market mood gauge: the wrong way round.** Round 189 held the Nifty future in months when few NSE shares closed locked at their upper price limit and stepped aside or went short when many did. On 2010 to 2020 it lost 2.7% and 5.5% a year beyond the market (Newey-West t −1.15 and −1.14): busy months for locked upper closes were followed by better Nifty months, not worse. Nothing was tested. The bar is now 0.000179, set by 279 tests.
- **Fading foreign investors' daily flows over a month or a quarter: nothing.** Round 190 turned round 183's rule round, shorting the Nifty future after heavy foreign buying and buying it after selling, but read the flows only every 20 or 60 trading days to save costs. On 2011 to 2020 it made 0.4% and −0.7% a year beyond the market (Newey-West t 0.07 and −0.09), so nothing was tested. The bar is now 0.000179, set by 280 tests.
- **Fading only extreme weeks of foreign flows: nothing.** Round 191 shorted the Nifty future after unusually heavy foreign buying (the 5-day sum of NSDL's daily flows above the 80th or 90th percentile of the past year), bought it after unusually heavy selling, and stayed flat otherwise. On 2011 to 2020 it made −1.0% and 0.1% a year beyond the market (Newey-West t −0.27 and 0.02), so nothing was tested. The bar is now 0.000178, set by 281 tests.
- **Long-term winners in stock futures: just short of qualifying.** Round 192 turned round 69's long-term reversal round, buying the stock futures whose shares rose most over the three years before the last one and selling those that fell most. On 2016 to 2020 it made 12.9% and 15.8% a year beyond the market with 10 and 20 a side (Newey-West t 1.45 and 1.93), with a fit-year beta near −0.4, so nothing was frozen or tested. The bar is now 0.000177, set by 282 tests.
- **Fear abroad as a buy signal for the Nifty: nothing.** Round 193 held the Nifty future in months when the US VIX was above its median of the previous two years and stayed flat or short otherwise. On 2010 to 2020 it made 0.5% and 0.9% a year beyond the market (Newey-West t 0.22 and 0.19), so nothing was tested. The bar is now 0.000177, set by 283 tests.
- **Nominal price illusion: qualified on the fit, failed the test.** Round 194 bought the stock futures with the highest price per share and sold those with the lowest (after Birru and Wang 2016). With 20 a side it made 24.9% a year beyond the market on 2016 to 2020 (Newey-West t 2.56), and that setting was frozen. On January 2021 to November 2026 it lost 6.9% a year (p 0.90), up in 2 of 6 years, so it fails. The bar is now 0.000176, set by 284 tests.
- **Supertrend, the retail traders' trend line: nothing.** Round 195 held the Nifty future while its Supertrend (10-day average true range, multiple 3) pointed up, and stayed flat or short while it pointed down. On 2008 to 2020 it made 1.2% and 2.6% a year beyond the market (Newey-West t 0.47 and 0.50), so nothing was tested. The bar is now 0.000175, set by 285 tests.
- **The 2-day RSI pullback rule: nothing.** Round 196 bought the Nifty future after a sharp two-day dip (2-day RSI below 5 or 10) and sold once it bounced (RSI above 70), a rule made popular by Connors and Alvarez (2009). Traded a day after the signal, as this project's rules require, it lost 2.5% and 1.2% a year beyond the market on 2008 to 2020 (Newey-West t −1.07 and −0.49), so nothing was tested. The bar is now 0.000175, set by 286 tests.
- **Long-term winners within their industry: the edge goes with the lean.** Round 197 scored round 192's long-term winners against their return-based industry. The fit-year beta fell from about −0.4 to near zero, and so did the gain: 5.7% and 2.7% a year beyond the market on 2016 to 2020 with 10 and 20 a side (Newey-West t 0.82 and 0.41), so nothing was tested. The bar is now 0.000174, set by 287 tests.
- **Market breadth: data check failed.** Round 198 meant to hold the Nifty future in months when more NSE shares rose than fell, by more than usual, among shares trading at least Rs 50 lakh a day. Its plan needed 10,000 such share-days in a month, which 2011 to 2014 often lacked, so only 56% of fit months had a reading against the 90% needed, and nothing was fitted. The bar is now 0.000174, set by 288 tests.
- **Market breadth, run in full: nothing.** Round 199 ran round 198's breadth rule with a floor every month clears. Holding the Nifty future in months when more NSE shares rose than fell, by more than usual, and staying flat or short otherwise made 0.7% and 1.3% a year beyond the market on 2010 to 2020 (Newey-West t 0.28 and 0.27), so nothing was tested. The bar is now 0.000173, set by 289 tests.
- **The quarter's losers in the next quarter's first week: a small bounce that costs take.** Round 200 bought the 20 or 40 shares among the 200 most traded that fell most over each quarter, at the close after the quarter's last month end, against a Nifty futures short, and sold them five trading days later. Before costs they beat the market by 4.6% and 3.6% a year on 2010 to 2020 (t 2.70 and 2.42), but after costs only 2.6% and 1.6% (Newey-West t 1.55 and 1.11), so nothing was tested. The bar is now 0.000172, set by 290 tests.
- **Monthly month-turn bounce in stock futures: none.** Round 201 bought the futures of the 10 or 20 F&O shares that fell most over each month, at the close after the month's last file day, against a Nifty futures short, and sold them five days later. On July 2016 to December 2020 it lost 5.1% and 3.7% a year beyond the market (Newey-West t −1.21 and −1.25), before costs too, so nothing was tested. The bar is now 0.000172, set by 291 tests.
- **The quarter's losers held longer: the bounce is gone.** Round 202 held round 200's 20 quarter losers for 10 or 21 trading days instead of 5. On 2010 to 2020 it made 0.6% and −5.6% a year beyond the market (Newey-West t 0.25 and −1.35), so nothing was tested. The bar is now 0.000171, set by 292 tests.
- **Quarter losers among all liquid shares: they kept falling.** Round 203 widened round 200's quarter-turn rule to every NSE share trading at least Rs 50 lakh a day. The 20 or 40 biggest losers bought in the next quarter's first week lost heavily on 2010 to 2020, before costs too (Newey-West t −3.26 and −3.18, up in 2 of 11 years), so nothing was tested. The bar is now 0.000171, set by 293 tests.
- **Foreign bond flows as a sign for the Nifty: nothing.** Round 204 held the Nifty future while foreign investors' net purchases of Indian debt over the last 20 reporting days (NSDL) were above their median of the past year, and stayed flat or short otherwise. On 2011 to 2020 it made 2.3% and 4.4% a year beyond the market (Newey-West t 0.88 and 0.84), so nothing was tested. The bar is now 0.000170, set by 294 tests.
- **Foreign buying of new issues as a warning: close, not enough.** Round 205 held the Nifty future while foreign investors' net purchases in the primary market (IPOs, follow-ons and placements, from NSDL) over the last 60 reporting days were at or below their median of the previous two years, and stayed flat or short when they were heavier. On 2012 to 2020 it made 3.6% and 7.1% a year beyond the market (Newey-West t 1.80 and 1.74), up in 7 of 9 years, short of the t of 2 needed, so nothing was tested. The bar is now 0.000169, set by 295 tests.
- **The number of new listings: nothing.** Round 206 counted new company listings in NSE's share files (a symbol and ISIN never seen before) over the last six months and held the Nifty future while the count was at or below its two-year median, flat or short otherwise. On 2015 to 2020 it lost 2.4% and 4.9% a year beyond the market (Newey-West t −0.66 and −0.67), so nothing was tested. The bar is now 0.000169, set by 296 tests.
- **A firming rupee as a sign for the Nifty: nothing.** Round 207 held the Nifty future after months in which the rupee firmed against the dollar by more than its two-year median (RBI's reference rate, from NSDL's pages), flat or short otherwise. On 2012 to 2020 it made 1.7% and 3.4% a year beyond the market (Newey-West t 0.89 and 0.91), so nothing was tested. The bar is now 0.000168, set by 297 tests.
- **Implied correlation: data check failed.** Round 208 meant to hold the Nifty future while the correlation implied by the Nifty's and its 50 largest stock futures' option volatilities was above its 120-day median, short below (Buss, Schönleber and Vilkov 2019). 95 days on the Nifty calendar in 2017 to 2020 have no F&O file here, so 89.9% of fit days had a reading against the 90% needed, and nothing was fitted. The bar is now 0.000168, set by 298 tests.
- **Implied correlation: the opposite of the papers.** Round 209 ran round 208's rule with each day lacking an F&O file taking the last reading of the 5 days before. On 2017 to 2020, holding the Nifty future while implied correlation was above its 120-day median and shorting it below lost 16.0% and 8.0% a year beyond the market (Newey-West t −2.75 and −1.27), so nothing was tested. The bar is now 0.000167, set by 299 tests.
- **Selling after equity-raising news: qualified on the fit, failed the test.** Round 210 sold the stock futures of companies with GDELT articles in the last 60 days whose web addresses read as raising new equity (QIPs, rights and preferential issues), after Loughran and Ritter's new issues puzzle. It qualified on 2016 to 2020 (12.0% a year beyond the market, t 2.14, beta −1.26) but on 2021 to November 2026 earned 2.8% a year (p 0.33), up in 4 of 6 years. The bar is now 0.000167, set by 300 tests.
- **The tone of all results news as a sign for the Nifty: qualified on the fit, failed the test.** Round 211 held the Nifty future after months when the GDELT tone of all companies' quarterly-results news over the last 90 days was at or below its 12-month median, and shorted it after good-news months (Kothari, Lewellen and Warner 2006). It qualified on July 2017 to 2020 (15.5% a year beyond the market, t 2.05, beta −0.46) but on 2021 to November 2026 earned 1.9% a year (p 0.35). The bar is now 0.000166, set by 301 tests.
- **India against emerging markets: the opposite of momentum.** Round 212 held the Nifty future while India's dollar return over the twelve months before the current month beat the EEM ETF's, flat or short otherwise (country momentum, after Asness, Moskowitz and Pedersen 2013). On 2009 to 2020 it lost 5.8% and 11.5% a year beyond the market (Newey-West t −2.29 and −2.24), so nothing was tested. The bar is now 0.000166, set by 302 tests.
- **India against emerging markets, turned round: costs took the edge.** Round 213, chosen from round 212's fit, held the Nifty future while India's dollar return over the last twelve months (skipping the latest) trailed the EEM ETF's, flat or short otherwise. On 2009 to 2020 it made 4.7% and 9.2% a year beyond the market after costs (Newey-West t 1.84 and 1.79; 2.02 before costs), so nothing was tested. The bar is now 0.000165, set by 303 tests.
- **The US yield curve as a sign for the Nifty: nothing.** Round 214 held the Nifty future after months when the US 10-year yield less the 13-week bill yield was above its 24-month median, flat or short otherwise (Campbell 1987; Fama and French 1989). On 2010 to 2020 it made 4.1% and 7.7% a year beyond the market (Newey-West t 1.19 and 1.11), so nothing was tested. The bar is now 0.000164, set by 304 tests.
- **The copper-to-gold ratio as a sign for the Nifty: nothing.** Round 215 held the Nifty future after months when copper's price over gold's had risen over three months, flat or short otherwise (after work on industrial metals leading stock returns). On 2009 to 2020 it made 2.4% and 4.7% a year beyond the market (Newey-West t 0.98 and 0.96), so nothing was tested. The bar is now 0.000164, set by 305 tests.
- **US credit as a sign for the Nifty: nothing.** Round 216 held the Nifty future after months when high-yield bonds (HYG) had beaten Treasuries (IEF) over three months, flat or short otherwise (after Gilchrist and Zakrajšek 2012). On 2009 to 2020 it made 2.1% and 4.3% a year beyond the market (Newey-West t 0.89 and 0.94), so nothing was tested. The bar is now 0.000163, set by 306 tests.
- **Selling after news of a top officer or director leaving: nothing.** Round 217 sold the stock futures of companies with GDELT articles in the last 60 days whose web addresses read as a chief executive, finance chief, chairman, director or auditor resigning (Warner, Watts and Wruck 1988). On 2016 to 2020 it made 11.4% a year beyond the market (Newey-West t 1.12), up in only 2 of 5 years, so nothing was tested. The bar is now 0.000163, set by 307 tests.
- **Selling after news of capacity expansion: nothing.** Round 218 sold the stock futures of companies with GDELT articles in the last 30 or 60 days whose web addresses read as capex, a capacity addition or a new plant (Titman, Wei and Xie 2004). On 2016 to 2020 it made 14.0% and 7.6% a year beyond the market (Newey-West t 1.30 and 0.99), up in 2 and 3 of 5 years, so nothing was tested. The bar is now 0.000162, set by 308 tests.
- **The skew premium in Nifty options: close, but not enough.** Round 219 sold the monthly Nifty put about 3% or 5% below the index and bought the call the same distance above, held to expiry with round 7's prices and costs (Kozhan, Neuberger and Schneider 2013). On 2009 to 2020 it made 2.2% and 2.1% a year beyond the market (Newey-West t 1.75 and 1.33), up in 10 and 8 of 12 years, so nothing was tested. The bar is now 0.000162, set by 309 tests.
- **A Nifty calendar spread: data check failed.** Round 220 meant to sell the near-month at-the-money Nifty straddle and buy the following month's straddle at the same strike (after Eraker and Wu 2017 and Johnson 2017 on the term structure of volatility premia). The following month's options at that strike often did not trade on the entry day, so only 69.4% of fit months had all four prices against the 90% needed, and nothing was fitted. The bar is now 0.000161, set by 310 tests.
- **The Nifty calendar spread: the opposite of the papers.** Round 221 ran round 220's spread with the following month's straddle at its own at-the-money strike: sell the near-month Nifty straddle, buy the next month's, and sell the long leg back the day after the near expiry. On 2009 to 2020 it lost 5.0% and 4.4% a year beyond the market (Newey-West t −3.59 and −2.47), so nothing was tested. The bar is now 0.000161, set by 311 tests.
- **Prospect theory value: the opposite of the paper.** Round 222 sold the stock futures whose shares' last five years of monthly returns a prospect-theory investor would value most and bought those valued least (Barberis, Mukherjee and Wang 2016). On 2016 to 2020 it lost 21.7% and 25.7% a year beyond the market (Newey-West t −1.33 and −2.35), up in 1 of 5 years, so nothing was tested. The bar is now 0.000160, set by 312 tests.
- **The skew premium a quarter at a time: smaller, not cheaper.** Round 223, chosen from round 219's fit, sold the Nifty put 3%, 5% or 7% below the index and bought the call the same distance above on the expiry three months out, four times a year, to pay the legs less often. On 2009 to 2020 it made 0.2% to 0.7% a year beyond the market (Newey-West t 0.14 to 0.50), so nothing was tested. The bar is now 0.000160, set by 313 tests.
- **The skew premium in Bank Nifty options: close again, not enough.** Round 224, chosen from round 219's fit, ran its rule on Bank Nifty: sell the monthly put 3% or 5% below the index, buy the call the same distance above, held to expiry. On 2009 to 2020 it made 2.9% and 2.6% a year beyond the Bank Nifty (Newey-West t 1.66 and 1.27), up in 9 of 12 years, so nothing was tested. The bar is now 0.000159, set by 314 tests.
- **Holding shares into their results: nothing there.** Round 225 bought the stock futures of shares whose quarterly results were due before the next expiry, with the date predicted from GDELT's results news a year or a quarter earlier (the earnings announcement premium of Frazzini and Lamont 2007). On 2017 to 2020 it made 3.5% and 2.4% a year beyond the market (Newey-West t 0.47 and 0.30), up in 2 of 4 years, so nothing was tested. The bar is now 0.000159, set by 315 tests.
- **The two skew trades together: still short of the fit's bar.** Round 226, chosen from rounds 219 and 224's fits, held half of each: the Nifty and the Bank Nifty put sold x below and call bought x above. On 2009 to 2020 the 3% wings made 2.5% a year beyond the markets (Newey-West t 1.81, 2.09 before costs) and the 5% wings 2.4% (t 1.39), so nothing was tested. The bar is now 0.000158, set by 316 tests.
- **Foreign investors' sector flows: the data check failed.** Round 227 planned to hold the sectors that foreign portfolio investors had just bought most of, from NSDL's fortnightly sector reports. NSDL lists no report for most of 2014 and much of 2015, so only 85.5% of the fit years' fortnights had one, short of the 90% the plan required, and nothing was fitted. The bar is now 0.000158, set by 317 tests.
- **Foreign investors' sector flows, on the years with full reports: nothing there.** Round 228 ran round 227's rule on 2016 to 2020, where NSDL lists every fortnight but two. Holding the two or three sectors that foreign investors had just bought most of lost 2.1% to 5.7% a year beyond the Nifty after costs (Newey-West t −0.44 to −1.21), so nothing was tested. The bar is now 0.000157, set by 318 tests.
- **Three near misses held together: qualified on the fit, failed the test.** Round 229 held round 213's Nifty timing against emerging markets and rounds 219 and 224's Nifty and Bank Nifty skew trades in one book, weighted by their fit-year volatility. On 2009 to 2020 it made 2.9% a year beyond the markets (Newey-West t 2.13), so it was frozen and tested once: on 2021 to 2026 it made 1.9% a year and was up in all 6 years, but its p of 0.11 is far from the bar of 0.000157, set by 319 tests. It fails.
- **Foreign investors' bond buying as a sign for the Nifty: nothing.** Round 230 held the Nifty future after months when foreign portfolio investors' net buying of Indian debt, from NSDL's daily figures, was above its two-year median. On 2012 to 2020 it lost 2.6% a year beyond the market when flat otherwise and 5.2% when short (Newey-West t −0.85 for both), so nothing was tested. The bar is now 0.000156, set by 320 tests.
- **Wikipedia views before Nifty moves: some sign, not enough.** Round 231 shorted the Nifty future after weeks when English Wikipedia views of the F&O companies' pages rose above their recent mean and held it long otherwise, after Moat and others (2013). On 2016 to 2020 it made 4.2% a year beyond the market with a 3-week mean (Newey-West t 0.66) and 9.4% with a 6-week mean (t 1.45, up in 4 of 5 years), so nothing was tested. The bar is now 0.000156, set by 321 tests.
- **The Nifty in results season: the wrong way round.** Round 232 held the Nifty future only in the eight months when most Indian companies report (after Savor and Wilson 2016), flat or short in March, June, September and December. On 2009 to 2020 it lost 2.7% a year beyond the market when flat otherwise and 5.2% when short (Newey-West t −0.93 and −0.87), up in 4 of 12 years, so nothing was tested. The bar is now 0.000155, set by 322 tests.
- **Wikipedia views of the market's own pages: not run, too dear.** Round 233 planned round 231's weekly rule on the views of the Nifty 50, Sensex and exchange pages. BigQuery's dry run put the fit years' data at about $15, four times the plan's estimate, so the round stopped before any data was pulled. It still counts as a test, so the bar is now 0.000155, set by 323 tests.
- **Metal shares after copper rose: nothing.** Round 234 held the Nifty Metal index against a Nifty futures short after months when COMEX copper had risen over the last one or three months, on the idea that Mumbai is slow to price world metal moves (after Hong, Torous and Valkanov 2007). On 2009 to 2020 it lost 6.7% and 3.0% a year beyond the Nifty (Newey-West t −1.32 and −0.67), so nothing was tested. The bar is now 0.000154, set by 324 tests.
- **The next tier after foreign selling: nothing.** Round 235 held the Nifty Next 50 against a Nifty futures short after months when foreign portfolio investors bought less Indian equity than usual (below their two-year median) or sold on balance. On 2012 to 2020 it lost 0.4% and 2.5% a year beyond the Nifty (Newey-West t −0.24 and −1.88), so nothing was tested. The bar is now 0.000154, set by 325 tests.
- **Midcaps after fear: too weak.** Round 236 held the Nifty Midcap 50 against a Nifty futures short after months that ended with India VIX above its two-year median or 75th percentile. On 2010 to 2020 it made 1.3% and 1.2% a year beyond the Nifty (Newey-West t 0.58 and 0.66), so nothing was tested. The bar is now 0.000153, set by 326 tests.
- **IT shares after the Nasdaq rose: close, not enough.** Round 237 held the Nifty IT index against a Nifty futures short after months when the Nasdaq had risen over the last one or three months (after Rapach, Strauss and Zhou 2013). On 2009 to 2020 it made 6.4% and 9.6% a year beyond the Nifty (Newey-West t 1.25 and 1.87), so nothing was tested. The bar is now 0.000153, set by 327 tests.
- **Pharma shares after a weaker rupee: nothing.** Round 238, chosen after round 6's rupee rule for IT, held the Nifty Pharma index against a Nifty futures short after the rupee had weakened against the dollar over the last one or three months. On 2009 to 2020 it made −1.4% and 4.3% a year beyond the Nifty (Newey-West t −0.31 and 0.86), so nothing was tested. The bar is now 0.000152, set by 328 tests.
- **Auto shares after oil fell: nothing.** Round 239 held the Nifty Auto index against a Nifty futures short after Brent had fallen over the last one or three months (after Driesprong, Jacobsen and Maat 2008). On 2009 to 2020 it lost 4.6% and 1.6% a year beyond the Nifty (Newey-West t −1.74 and −0.58), so nothing was tested. The bar is now 0.000152, set by 329 tests.
- **FMCG shares after fear: nothing.** Round 240, chosen after round 236's fit, held the Nifty FMCG index against a Nifty futures short after months that ended with India VIX above its two-year median or 75th percentile. On 2010 to 2020 it made −0.2% and −2.3% a year beyond the Nifty (Newey-West t −0.09 and −1.27), so nothing was tested. The bar is now 0.000152, set by 330 tests.
- **Dividend increases in the news: the data check failed.** Round 241 planned to buy the stock futures of companies with GDELT news of a dividend increase in the last 60 or 120 days (after Michaely, Thaler and Womack 1995). Even with 120 days, only 87.0% of fit months had 3 or more such companies, short of the 90% the plan required, so nothing was fitted. The bar is now 0.000151, set by 331 tests.
- **Dividend increases over six months or a year: the wrong way round.** Round 242 ran round 241's rule with 180- and 365-day windows, which passed the data check. On 2016 to 2020 the companies with dividend-increase news lost 5.2% and 10.8% a year beyond the market (Newey-West t −0.91 and −2.32), up in 1 and 0 of 5 years, so nothing was tested. The bar is now 0.000151, set by 332 tests.
- **Selling after acquisition news: not strong enough.** Round 243 sold the stock futures of companies with GDELT acquisition news in the last 90 or 365 days. On 2016 to 2020 the short book made 6.7% and 4.8% a year beyond the market (Newey-West t 1.40 and 0.87), up in 3 and 2 of 5 years, so nothing qualified and nothing was tested. The bar is now 0.000150, set by 333 tests.
- **Buying after demerger news: the wrong way round.** Round 244 bought the stock futures of companies with GDELT demerger news in the last 180 or 365 days. On 2016 to 2020 the book lost 4.2% and 7.3% a year beyond the market (Newey-West t −0.57 and −1.08), up in 2 of 5 years, so nothing was tested. The bar is now 0.000150, set by 334 tests.
- **Selling after default or insolvency news: not strong enough.** Round 245 sold the stock futures of companies with GDELT default or insolvency news in the last 90 or 365 days. On 2016 to 2020 the short book made 5.3% and 6.6% a year beyond the market (Newey-West t 0.94 and 1.13), up in 2 of 5 years, so nothing qualified and nothing was tested. The bar is now 0.000149, set by 335 tests.
- **Buying after stock split or bonus news: nothing.** Round 246 bought the stock futures of companies with GDELT split or bonus-issue news in the last 180 or 365 days. On 2016 to 2020 the book lost 2.7% and 4.1% a year beyond the market (Newey-West t −0.49 and −0.59), up in 1 and 2 of 5 years, so nothing was tested. The bar is now 0.000149, set by 336 tests.
- **Selling index straddles across RBI policy days: nothing there.** Round 247 sold the delta-hedged at-the-money Nifty or Bank Nifty straddle at the close before each scheduled RBI policy announcement and bought it back at the close of the announcement day. On 2016 to 2020 the Nifty lost 0.3% a year and Bank Nifty made 0.3% (Newey-West t −0.98 and 0.40), so nothing was tested. The bar is now 0.000148, set by 337 tests.
- **Selling stock straddles outside results months: no better.** Round 248 sold round 12's hedged straddles on the 50 stocks with the most option open interest, leaving out the shares whose results GDELT news predicted inside the period. On April 2017 to December 2020 it made 1.5% and 1.4% a year beyond the market (Newey-West t 0.38 and 0.35), against 1.8% for round 12's book on the same window, so nothing was tested. The bar is now 0.000148, set by 338 tests.
- **Selling index straddles across Fed announcements: nothing there either.** Round 249 sold the delta-hedged at-the-money Nifty or Bank Nifty straddle at the last Indian close on or before each scheduled Fed announcement and bought it back at the next Indian close. On 2016 to 2020 the Nifty lost 0.6% a year and Bank Nifty made 0.2% (Newey-West t −0.92 and 0.32), so nothing was tested. The bar is now 0.000147, set by 339 tests.
- **Holding retail favourites short during the session: passes the bar, but not yet to be trusted.** Round 250, the first of the new approach, ranked the 200 most traded shares each day with a model retrained each January on earlier years only, bought the top 10 and sold the bottom 10 at the next open and closed both at the close. On 2021 to November 2026 it made 53.4% a year after costs (t 7.96, Sharpe 2.92, all 6 years up), which passes rule 4. Checks after the test found the gain sits in selling shares without futures at their opening-auction price; where a future exists, the future's own open to close shows nothing, and at twice the costs the book makes 4.6% a year. It needs a paper record with real fills. The bar is now 0.000147, set by 340 tests.
- **Stock futures held for a week or a month, picked by the same model: nothing qualifies.** Round 251's weekly book stopped at its data check (24 fit-year signal days have no F&O file). Round 252 filled those days from the shares and made 18.1% a year on 2016 to 2020 (t 1.36) with a beta of −0.51. Round 253 held a month, judged beyond the market: 12.6% and 15.0% a year, t 0.87 and 1.23. Nothing was tested. The bar is now 0.000146, set by 343 tests.
- **Switching between ETFs on the same index or gold: cannot be fitted.** Round 254 meant to swap the oldest Nifty, Next 50, Bank Nifty and gold ETFs for peers trading cheap against them. Before 2021 the peers were too thin: two families had a liquid peer on only 2.0% of fit days, so the data check failed. The bar is now 0.000145, set by 344 tests.
- **Setups from trading influencers: none survives.** Rounds 255 to 260 tested eleven: breakouts of yesterday's range, CPR, narrow CPR and NR7 on the Nifty and Bank Nifty; Supertrend, EMA 9/21, MACD and Connors RSI(2) on the Nifty; RSI(2), Supertrend, Donchian and Bollinger Bands on every stock future; open equals high or low; and buying strong IPO listings. Only NR7 on the Nifty qualified on its fit years (3.0% a year, t 2.88), and it lost 0.6% a year on 2021 to November 2026. The IPO rule had too few listings to fit. The bar is now 0.000140, set by 358 tests.
- **Intraday setups on minute bars lose to costs.** Round 261 tested the opening range breakout, VWAP, gap fades and first-half-hour momentum on minute bars of the Nifty and Bank Nifty futures (2011 to 2020). The breakout on Bank Nifty made 15.8% a year before costs (t 3.8), but every setup lost money after costs. The India bar is now 0.000138, set by 362 tests.
- **The 9:20 straddle on Nifty expiry days is the closest India rule yet.** Round 262 fitted it on 2021 to 2023 and it earned on 2024 to June 2026 (p 0.003, every year up, positive at 1.5 times costs), short of the bar of 0.000137 set by 365 tests; most of the gain came in 2024.
- **Buying new listings after the anchor lock-in ends nearly passed.** Round 271's long book made 38% a year on 2021 to November 2026 (t 3.75, every year up), but p 0.000182 missed the bar of 0.000133 set by 376 tests (now 0.000132 after 379), and much of it is the market.
- **Selling shares that more traders pay to borrow: nothing.** Round 274 used NSE's share-lending files for the first time. Selling the futures of stocks whose lending and borrowing fee both rose, and buying those where both fell, lost 8.7% a year beyond the market on 2016 to 2020 (t −0.96, 1 of 5 years up), so nothing was tested. The bar is now 0.000132, set by 379 tests.
- **Gold bonds before redemption: real but small.** Round 275 bought Sovereign Gold Bonds below their gold value before RBI buys them back, hedged with Gold BeES: 3.9% a year on capital used on 2023 to 2026 (p 0.033, every year up), far from the bar of 0.000132 set by 380 tests.
- **Crypto, searched on its own: nothing passes.** Rounds C1 to C22 tested 37 crypto ideas on daily Bitcoin and Ether closes, Wikipedia attention and Binance's coins, with their own bar. Holding Bitcoin above its 50-day average came closest (33% a year after costs on 2021 to November 2026, p 0.046 against a crypto bar of 0.0125); after India's 30% tax and 1% TDS it kept 9% to 21% a year.
- **Simple beats deep out of sample.** Predicting the mid 5 s ahead on the held-out day, a regularised logistic regression on OFI and imbalance features improves log loss over the class prior by up to 9.7%; a DeepLOB-style network manages at most 3.3%, and gradient boosting and an MLP are worse than the prior.

```
make build        # C++ library, tools, tests, benchmarks, Python package (editable)
make test         # GoogleTest (57 tests) + pytest (841 tests; 10 need real data)
make data-study   # one command: both Nasdaq ITCH days, md5 checked, AAPL MSFT INTC CSCO extracted
make studies      # real-data studies -> results/real/studies.json, docs/figures/real_*.png
make forecast     # out-of-sample mid-move forecasting benchmark (scikit-learn; --deep adds PyTorch)
make data-strategy # five more Nasdaq days, used once as the strategy's test
make strategy     # tune, validate, freeze-check and test the queue-aware maker -> results/strategy/
make scan         # round 2: every stock on 21 Nasdaq days through tf_scan (about 170 GB streamed, none kept)
make round2       # round 2: tune eight ideas on 2019-20, test the frozen rules once -> results/round2/
make data-french  # round 3: daily returns since 1926 from Kenneth French's data library (about 4 MB)
make round3       # round 3: tune five daily ideas on 1926-1999, test the frozen rules once on 2000 on -> results/round3/
make data-intl    # non-US test: Kenneth French's 21 country market files (about 2 MB)
make intl         # run round 3's rule 13 once on the country markets -> results/intl/
make data-regions # round 4: daily factors for Europe, Japan, Asia Pacific and North America (about 3 MB)
make round4       # round 4: tune four ideas on 1990-2006, test the frozen rules once on 2007 on -> results/round4/
make data-funds   # fund test: daily IMTM and EFA prices from Yahoo Finance (about 1 MB)
make fund         # run round 4's state-gated momentum once on the real funds -> results/fund/
make data-india   # round 5: daily Nifty, Nifty Bank, Sensex, India VIX and S&P 500 from Yahoo Finance (about 3 MB)
make round5       # round 5: tune fourteen ideas on Nifty futures 2007-2016, test the frozen rules once on 2017 on -> results/round5/
make data-india6  # round 6: daily NSE sector indices, Nifty Midcap 50, Nifty Next 50 and dollar-rupee from Yahoo Finance (about 5 MB)
make round6       # round 6: tune eight sector and size ideas 2011-2018, test the frozen rule once on 2019 on -> results/round6/
make data-nseopt  # round 7: NSE F&O bhavcopy files for each entry day, from nsearchives.nseindia.com (needs round 5's data)
make round7       # round 7: tune six option-selling ideas on 2009-2016 expiries, test the frozen rules once on 2017 on -> results/round7/
make data-nsecm   # round 8: NSE daily share and delivery files since Oct 2007 from nsearchives.nseindia.com, and split events from Yahoo Finance
make round8       # round 8: tune six stock-picking ideas on 2009-2016, test the frozen rules once on 2017 on -> results/round8/
make data-nsefo   # round 9: NSE F&O bhavcopy files for every trading day since May 2016, from nsearchives.nseindia.com (needs round 5's data)
make round9       # round 9: check the data and reproduce round 7, then run round 7's frozen hedged straddle once on four new option series -> results/round9/
make round10      # round 10: read stock futures and options from round 9's files, check them, tune five ideas on 2016-2020 expiries, then run the frozen rules once on 2021 onwards -> results/round10/
make round11      # round 11: round 10's build-up rule reversed and two reversal ideas in stock futures, tuned on 2016-2020 expiries, then run once on 2021 onwards -> results/round11/
make round12      # round 12: sell or buy delta-hedged straddles on NSE stock options, tuned on 2016-2020 expiries, then run once on 2021 onwards -> results/round12/
make round13      # round 13: round 12's short straddles re-hedged weekly or not at all, tuned on 2016-2020 expiries, then run once on 2021 onwards -> results/round13/
make data-nseoi   # round 14: NSE's daily participant-wise open interest files since 2012, from nsearchives.nseindia.com (needs round 5's data)
make round14      # round 14: trade the Nifty future weekly on who holds index futures, tuned on 2012-2018, then run once on 2019 onwards -> results/round14/
make round15      # round 15: betting against beta, lottery stocks and steady winners in NSE stock futures, tuned on 2016-2020 expiries, then run once on 2021 onwards -> results/round15/
make round16      # round 16: betting against beta with each side held at a beta of one, one fixed rule, run once on 2021 onwards -> results/round16/
make round17      # round 17: same-calendar-month seasonality in NSE shares, tuned on 2009-2016, then run once on 2017 onwards -> results/round17/
make round18      # round 18: volume shocks in NSE shares, tuned on 2009-2016, then run once on 2017 onwards -> results/round18/
make round19      # round 19: round 18's volume ratio long-short in NSE stock futures, tuned on 2016-2020 expiries, then run once on 2021 onwards -> results/round19/
make round20      # round 20: sell the 20 most neglected NSE stock futures against Nifty futures, one fixed rule, run once on 2021 onwards -> results/round20/
make round21      # round 21: the moon and Nifty futures, tuned on 2007-2016, then run once on 2017 onwards if anything qualifies -> results/round21/
make round22      # round 22: the moon study's own rule, fixed after round 21 and run once on 2017 onwards -> results/round22/
make round23      # round 23: frog-in-the-pan momentum on NSE shares, tuned on 2009-2016, then run once on 2017 onwards if anything qualifies -> results/round23/
make round24      # round 24: last month's 40 biggest winners among NSE shares, one fixed rule, run once on 2017 onwards -> results/round24/
make round25      # round 25: shares that lagged their usual companions on round 10's long-short stock-futures book, tuned on 2016-2020 expiries, then run once on 2021 onwards if anything qualifies -> results/round25/
make round26      # round 26: rising against falling delivery share on round 10's long-short stock-futures book, tuned on 2016-2020 expiries, then run once on 2021 onwards if anything qualifies -> results/round26/
make round27      # round 27: round 26's delivery rule at N = 20, fixed after its fit and run once on 2021 onwards -> results/round27/
make round28      # round 28: shares' overnight moves on round 10's long-short stock-futures book, tuned on 2016-2020 expiries, then run once on 2021 onwards if anything qualifies -> results/round28/
make round29      # round 29: stock futures rollover against its usual on round 10's long-short book, tuned on 2016-2020 expiries, then run once on 2021 onwards if anything qualifies -> results/round29/
make round30      # round 30: the least liquid stock futures against the most liquid on round 10's long-short book, tuned on 2016-2020 expiries, then run once on 2021 onwards if anything qualifies -> results/round30/
make round31      # round 31: stock futures near their 52-week high against those far below it on round 10's long-short book, tuned on 2016-2020 expiries, then run once on 2021 onwards if anything qualifies -> results/round31/
make round32      # round 32: sell hedged straddles where the option volatility curve is most inverted, on round 12's machine; the data check failed, so it stops there -> results/round32/
make data-fomc    # the Fed's scheduled meeting dates, 1997-2026, from www.federalreserve.gov -> data/fomc/
make round33      # round 33: Nifty futures held into scheduled Fed announcements on round 5's machine, tuned on 2007-2016, then run once on 2017 onwards if anything qualifies -> results/round33/
make data-rbi     # the RBI's monetary policy listing, one page per financial year 2007-08 to 2026-27, from www.rbi.org.in -> data/rbi/
make round34      # round 34: Bank Nifty futures held into RBI policy announcements on round 5's machine, tuned on 2007-2016, then run once on 2017 onwards if anything qualifies -> results/round34/
make round35      # round 35: shares added to the Nifty 50, bought after the announcement and sold at the funds' close against Nifty, tuned on 2009-2016, then run once on 2017 onwards if anything qualifies -> results/round35/
make round36      # round 36: shares entering NSE's F&O ban, bought at the close and held 5 or 10 days against Nifty, tuned on 2009-2016, then run once on 2017 onwards if anything qualifies -> results/round36/
make round37      # round 37: shares dropped from the Nifty 50, bought at the funds' selling close and held 10 or 20 days against Nifty, tuned on 2009-2016, then run once on 2017 onwards if anything qualifies -> results/round37/
make round38      # round 38: the 200 most traded shares with the worst return over months t-35 to t-12, bought against Nifty each month end, tuned on 2009-2016, then run once on 2017 onwards if anything qualifies -> results/round38/
make round39      # round 39: the 200 most traded shares with the best return over months t-35 to t-12, bought against Nifty each month end, tuned on 2009-2016, then run once on 2017 onwards if anything qualifies -> results/round39/
make round40      # round 40: shares bought after a split or bonus and held 60 or 120 days against Nifty, tuned on 2009-2016 if the data check passes -> results/round40/
make round41      # round 41: stock futures dear against their share bought, cheap ones sold, each month, tuned on 2016-2020 -> results/round41/
make round42      # round 42: the same score reversed, chosen after round 41's fit, tested once on 2021 onwards only if anything qualifies -> results/round42/
make round43      # round 43: stock futures traded least against their share bought, most sold, each month, tuned on 2016-2020 -> results/round43/
make round44      # round 44: round 42's cheap-against-dear futures with the gap taken at the trading close, tuned on 2016-2020 -> results/round44/
make round45      # round 45: shares added to the Nifty Next 50, bought after the announcement and sold at the funds' close against Nifty, tuned on 2009-2016 -> results/round45/
make round46      # round 46: residual momentum, the shares with the best return beyond Nifty per unit of noise bought each month against Nifty, tuned on 2009-2016 -> results/round46/
make round47      # round 47: round 46's residual momentum on round 10's long-short stock futures book, tuned on 2016-2020 -> results/round47/
make round48      # round 48: pairs trading in stock futures by the distance method, tuned on 2016-2020, then run once on 2021 onwards -> results/round48/
make round49      # round 49: residual reversal in stock futures, tuned on 2016-2020 (nothing qualified, so no test) -> results/round49/
make round50      # round 50: four stock-futures signals combined by average rank, tuned on 2016-2020, then run once on 2021 onwards -> results/round50/
make round51      # round 51: one-day short straddles on weekly Nifty and Bank Nifty options, tuned on expiries to 2020 (nothing qualified, so no test) -> results/round51/
make round52      # round 52: twelve-month momentum on round 10's long-short stock futures book, tuned on 2016-2020 (nothing qualified, so no test) -> results/round52/
make round53      # round 53: rotation among five stock-futures signals by their recent returns, tuned on 2016-2020 (nothing qualified, so no test) -> results/round53/
make round54      # round 54: futures of shares expected to pay a dividend that month, tuned on 2016-2020 (nothing qualified, so no test) -> results/round54/
make round55      # round 55: four futures signals weighted by their past regression slopes, tuned on 2016-2020 (nothing qualified, so no test) -> results/round55/
make round56      # round 56: dual momentum among four NSE ETFs and gold, tuned on 2008-2016 (nothing qualified, so no test) -> results/round56/
make round57      # round 57: index futures toward max pain before each option expiry, tuned on 2016-2020 (nothing qualified, so no test) -> results/round57/
make round58      # round 58: index futures away from max pain on the day before expiry, frozen, tested once on 2021-2026 -> results/round58/
make round59      # round 59: stock futures toward or away from max pain before the monthly expiry, tuned on 2016-2020 (nothing qualified, so no test) -> results/round59/
make round60      # round 60: round 59's book away from max pain with 5, 10 or 20 shares a side (nothing qualified, so no test) -> results/round60/
make round61      # round 61: the month's winning stock futures bought on the day before the monthly expiry (nothing qualified, so no test) -> results/round61/
make round62      # round 62: four weak edges in one book, weighted on 2016-20 and tested once on 2021-26 (passes) -> results/round62/
make paper        # the paper record for round 62's book: the latest NSE and ETF files -> paper/round62/
make round63      # round 63: stocks ranked by the month's change in call and put implied volatility (nothing qualified, so no test) -> results/round63/
make round64      # round 64: stock futures ranked by realised less implied volatility, tested once on 2021-26 (fails) -> results/round64/
make round65      # round 65: calm against erratic stock futures, tested once on 2021-26 (fails) -> results/round65/
make round66      # round 66: momentum, lottery and 52-week high on stock futures fitted on 2010-20, tested once on 2021-26 (all fail) -> results/round66/
make round67      # round 67: put skew and futures carry on stock futures fitted on 2010-20 (nothing qualified, so no test) -> results/round67/
make round68      # round 68: put-call ratio and frog in the pan on stock futures fitted on 2010-20 (nothing qualified, so no test) -> results/round68/
make round69      # round 69: same-month seasonality and long-term reversal on stock futures fitted on 2013-20 (nothing qualified, so no test) -> results/round69/
make round70      # round 70: futures volume shocks and open-interest growth fitted on 2010-20 (nothing qualified, so no test) -> results/round70/
make round71      # round 71: residual and intermediate momentum on stock futures fitted on 2011-20 (nothing qualified, so no test) -> results/round71/
make round72      # round 72: downside beta and coskewness on stock futures fitted on 2011-20 (nothing qualified, so no test) -> results/round72/
make round73      # round 73: basis momentum in stock futures fitted on 2011-20 (nothing qualified, so no test) -> results/round73/
make round74      # round 74: price acceleration and return skewness on stock futures fitted on 2011-20 (nothing qualified, so no test) -> results/round74/
make round75      # round 75: futures churn and news-day drift fitted on 2010-20 (nothing qualified, so no test) -> results/round75/
make round76      # round 76: dear against cheap stock futures, fitted on 2010-20, tested once on 2021-26 (fails) -> results/round76/
make round77      # round 77: Nifty and Bank Nifty futures timed by put-call ratio, open-interest build-up and rollover, fitted on 2010-20 (nothing qualified) -> results/round77/
make round78      # round 78: weekly and residual weekly reversal in stock futures, fitted on 2010-20 (nothing qualified) -> results/round78/
make round79      # round 79: the Nifty future timed by FII and client index futures positioning, fitted on 2012-20 (nothing qualified) -> results/round79/
make round80      # round 80: the Nifty future following clients' index futures positioning, fitted on 2012-20, tested once on 2021-26 (fails) -> results/round80/
make round81      # round 81: option to share trading and put to call trading in stock futures, fitted on 2010-20 (nothing qualified) -> results/round81/
make round82      # round 82: price delay and steady trading in stock futures, fitted on 2011-20 (nothing qualified) -> results/round82/
make round83      # round 83: sell stock futures new to the F&O segment; the data check failed, so it stops there -> results/round83/
make round84      # round 84: the Nifty future timed by the variance risk premium, fitted on 2010-20 (nothing qualified) -> results/round84/
make round85      # round 85: the Nifty future timed by its put skew and implied volatility term structure, fitted on 2011-20 (nothing qualified) -> results/round85/
make round86      # round 86: the Nifty future timed by lagged oil and dollar index moves, fitted on 2010-20 (nothing qualified) -> results/round86/
make round87      # round 87: signed rollover and build-up in stock futures, fitted on 2010-20 (nothing qualified) -> results/round87/
make round88      # round 88: a walk-forward learned combination of 28 stock-futures scores, fitted on 2014-20 (nothing qualified) -> results/round88/
make round89      # round 89: last fortnight's winners in stock futures held to the next expiry, fitted on 2010-20 (nothing qualified) -> results/round89/
make round90      # round 90: Nifty and Bank Nifty futures timed by fading a rich futures premium, fitted on 2011-20 (nothing qualified) -> results/round90/
make round91      # round 91: the Nifty future timed by the average correlation of its stocks, fitted on 2011-20 (nothing qualified) -> results/round91/
make round92      # round 92: futures open interest against share trading in stock futures, fitted on 2010-20 (nothing qualified) -> results/round92/
make round93      # round 93: the Nifty future timed by foreign investors' monthly flows, fitted on 2010-20 (nothing qualified) -> results/round93/
make round94      # round 94: the Nifty future timed by the tone and conflict of GDELT's news about India, fitted on 2014-20 (nothing qualified) -> results/round94/
make round95      # round 95: the Nifty future timed by lagged US 10-year yield moves, fitted on 2010-20 (nothing qualified) -> results/round95/
make round96      # round 96: attention shocks and neglected shares from Wikipedia page views, fitted on 2016-20 (nothing qualified) -> results/round96/
make round97      # round 97: news tone and little news from GDELT's Global Knowledge Graph, fitted on 2016-20 (nothing qualified) -> results/round97/
make round98      # round 98: fading retail enthusiasm, overnight moves, attention shocks and news tone together, fitted on 2016-20 (nothing qualified) -> results/round98/
make round99      # round 99: big moves drift with news and reverse without it, GDELT news, fitted on 2016-20 (nothing qualified) -> results/round99/
make round100     # round 100: hedged short straddles on Wikipedia attention shocks, fitted on 2016-20 (nothing qualified) -> results/round100/
make round101     # round 101: business-group spillovers, fitted on 2016-20 (nothing qualified) -> results/round101/
make round102     # round 102: the slope of stock option implied volatility (data check failed) -> results/round102/
make round103     # round 103: high dividend yield -> results/round103/
make round104     # round 104: shares linked in the news -> results/round104/
make round105     # round 105: selling index straddles overnight -> results/round105/
make round106     # round 106: selling index straddles over weekends -> results/round106/
make round107     # round 107: uncertainty about a share's volatility -> results/round107/
make round108     # round 108: dividend growth -> results/round108/
make round109     # round 109: selling out-of-the-money stock strangles -> results/round109/
make round110     # round 110: credit-rating news -> results/round110/
make round111     # round 111: news with regulators and investigators -> results/round111/
make round112     # round 112: speculative call buying -> results/round112/
make round113     # round 113: implied volatility against its own year (data check failed) -> results/round113/
make round114     # round 114: selling index straddles at the open of expiry day -> results/round114/
make round115     # round 115: expiry-day straddles on both indexes together -> results/round115/
make round116     # round 116: physical momentum -> results/round116/
make round117     # round 117: news network degree -> results/round117/
make round118     # round 118: fading joint news coverage -> results/round118/
make round119     # round 119: short index strangles in the last three days -> results/round119/
make round120     # round 120: promoter deals and buybacks in the news -> results/round120/
make round121     # round 121: buying stock futures after a large one-month fall -> results/round121/
make round122     # round 122: timing the Nifty from who holds index options -> results/round122/
make round123     # round 123: selling straddles where option buyers have kept losing -> results/round123/
make round124     # round 124: cash-and-carry on the dearest stock futures -> results/round124/
make round125     # round 125: the dearest futures' carry, with the shares kept -> results/round125/
make round126     # round 126: stocks on the edge of the market's network -> results/round126/
make round127     # round 127: order wins in the news -> results/round127/
make round128     # round 128: brokers' upgrades and downgrades in the news -> results/round128/
make round129     # round 129: buying after brokers' upgrades -> results/round129/
make round130     # round 130: bonus issues and stock splits in the news -> results/round130/
make round131     # round 131: the overnight tug of war -> results/round131/
make round132     # round 132: rising against falling average trade size -> results/round132/
make round133     # round 133: the trend factor -> results/round133/
make round134     # round 134: reversal among drifting shares -> results/round134/
make round135     # round 135: Nifty ETFs bought at a discount -> results/round135/
make round136     # round 136: call against put open-interest growth -> results/round136/
make round137     # round 137: selling new stock-futures entrants -> results/round137/
make round138     # round 138: timing the Nifty with cross-sectional tail risk -> results/round138/
make round139     # round 139: the Nifty after low tail risk -> results/round139/
make round140     # round 140: option-active stock futures in the expiry week -> results/round140/
make round141     # round 141: selling option-active stock futures in the expiry week -> results/round141/
make round142     # round 142: option-active stock futures in the week after expiry -> results/round142/
make round143     # round 143: option-quiet against option-active stock futures, held all month -> results/round143/
make round144     # round 144: the tone of quarterly-results news -> results/round144/
make round145     # round 145: drift after the price reaction to quarterly results -> results/round145/
make round146     # round 146: peer momentum from return-based industries -> results/round146/
make round147     # round 147: following proprietary desks in index futures -> results/round147/
make round148     # round 148: continuing overreaction -> results/round148/
make round149     # round 149: closes below the day's midpoint -> results/round149/
make round150     # round 150: sensitivity to India VIX -> results/round150/
make round151     # round 151: salience theory -> results/round151/
make round152     # round 152: timing the Nifty with return dispersion -> results/round152/
make round153     # round 153: timing the Nifty with the 52-week and record highs -> results/round153/
make round154     # round 154: the busy month a year ago -> results/round154/
make round155     # round 155: liquidity risk -> results/round155/
make round156     # round 156: shares that hold up when liquidity dries up -> results/round156/
make round157     # round 157: late-day price pressure -> results/round157/
make round158     # round 158: the trend in trading activity -> results/round158/
make round159     # round 159: slow reaction to the rupee -> results/round159/
make round160     # round 160: continuing overreaction in the 200 most traded shares -> results/round160/
make round161     # round 161: drift after the biggest trading day -> results/round161/
make round162     # round 162: buying the biggest falls on heavy trading -> results/round162/
make round163     # round 163: selling stock futures after a day of very heavy trading -> results/round163/
make round164     # round 164: buying shares with no day of heavy trading -> results/round164/
make round165     # round 165: timing the Nifty with policy uncertainty in the news -> results/round165/
make round166     # round 166: selling stock futures after a jump on heavy trading -> results/round166/
make round167     # round 167: closes above the day's midpoint, ranked against beta -> results/round167/
make round168     # round 168: return kurtosis -> results/round168/
make round169     # round 169: the call-put information ratio -> results/round169/
make round170     # round 170: four weak fit-year signals combined -> results/round170/
make round171     # round 171: the four weak signals combined, ranked against beta -> results/round171/
make round172     # round 172: momentum ranked against beta -> results/round172/
make round173     # round 173: momentum in a book with equal betas on both sides -> results/round173/
make round174     # round 174: reversal within return-based industries -> results/round174/
make round175     # round 175: timing the Nifty with the market's delivery share -> results/round175/
make round176     # round 176: timing the Nifty with market turnover -> results/round176/
make round177     # round 177: timing the Nifty with average skewness -> results/round177/
make round178     # round 178: timing the Nifty with average stock variance -> results/round178/
make round179     # round 179: daytime reversal -> results/round179/
make round180     # round 180: timing the Nifty with its overnight returns -> results/round180/
make round181     # round 181: following domestic institutions in index futures -> results/round181/
make round182     # round 182: FIIs' stock futures positions as a market signal -> results/round182/
make round183     # round 183: following foreign investors' daily flows -> results/round183/ (downloads NSDL's daily pages)
make round184     # round 184: buying the tax year's biggest losers -> results/round184/
make round185     # round 185: shares locked at their upper price limit -> results/round185/
make round186     # round 186: locked upper closes, 5-purchase data check -> results/round186/
make round187     # round 187: buying after a locked lower close -> results/round187/
make round188     # round 188: a learned map from last month's daily returns -> results/round188/
make round189     # round 189: timing the Nifty with locked upper closes -> results/round189/
make round190     # round 190: fading FPI daily flows, held longer -> results/round190/
make round191     # round 191: fading only extreme weeks of FPI flows -> results/round191/
make round192     # round 192: long-term winners in stock futures -> results/round192/
make round193     # round 193: timing the Nifty with the US VIX -> results/round193/ (downloads the VIX from Yahoo)
make round194     # round 194: nominal price illusion in stock futures -> results/round194/
make round195     # round 195: the Supertrend rule on Nifty futures -> results/round195/
make round196     # round 196: the 2-day RSI pullback rule on Nifty futures -> results/round196/
make round197     # round 197: long-term winners against their industry -> results/round197/
make round198     # round 198: timing the Nifty with market breadth -> results/round198/
make round199     # round 199: market breadth with a 5,000 share-day floor -> results/round199/
make round200     # round 200: the quarter's losers in the next quarter's first week -> results/round200/
make round201     # round 201: month losers in stock futures, first week of the next month -> results/round201/
make round202     # round 202: quarter losers held two weeks or a month -> results/round202/
make round203     # round 203: quarter losers among all liquid NSE shares -> results/round203/
make round204     # round 204: timing the Nifty with FPI daily bond flows -> results/round204/
make round205     # round 205: timing the Nifty with FPI primary-market buying -> results/round205/
make round206     # round 206: timing the Nifty with the number of new listings -> results/round206/
make round207     # round 207: timing the Nifty with the rupee's last month -> results/round207/
make round208     # round 208: timing the Nifty with implied correlation -> results/round208/
make round209     # round 209: implied correlation, carried over days with no file -> results/round209/
make round210     # round 210: selling stock futures after equity-raising news -> results/round210/
make round211     # round 211: timing the Nifty with the tone of all quarterly-results news -> results/round211/
make round212     # round 212: India against emerging markets, as a sign for the Nifty -> results/round212/
make round213     # round 213: India against emerging markets, turned round -> results/round213/
make round214     # round 214: timing the Nifty with the US yield curve -> results/round214/
make round215     # round 215: timing the Nifty with the copper-to-gold ratio -> results/round215/
make round216     # round 216: timing the Nifty with US credit -> results/round216/
make round217     # round 217: selling stock futures after news of a top officer or director leaving -> results/round217/
make round218     # round 218: selling stock futures after news of capacity expansion -> results/round218/
make round219     # round 219: the skew premium in Nifty options -> results/round219/
make round220     # round 220: selling the front of the Nifty volatility curve -> results/round220/
make round221     # round 221: the Nifty calendar spread, each leg at its own at-the-money strike -> results/round221/
make round222     # round 222: prospect theory value in stock futures -> results/round222/
make round223     # round 223: the Nifty skew premium, three months at a time -> results/round223/
make round224     # round 224: the skew premium in Bank Nifty options -> results/round224/
make round225     # round 225: buying stock futures in the month their results are due -> results/round225/
make round226     # round 226: the Nifty and Bank Nifty skew premiums held together -> results/round226/
make round227     # round 227: following foreign investors into sectors -> results/round227/
make round228     # round 228: following foreign investors into sectors, 2016 to 2020 -> results/round228/
make round229     # round 229: three fit-year near misses held together -> results/round229/
make round230     # round 230: timing the Nifty with foreign investors' bond buying -> results/round230/
make round231     # round 231: Wikipedia views of Indian companies before Nifty moves -> results/round231/
make round232     # round 232: the Nifty in results season -> results/round232/
make round233     # round 233: Wikipedia views of the Indian market's own pages (not run) -> results/round233/
make round234     # round 234: Indian metal shares after copper moves -> results/round234/
make round235     # round 235: the Nifty Next 50 against the Nifty after foreign selling -> results/round235/
make round236     # round 236: midcaps against the Nifty after fear -> results/round236/
make round237     # round 237: Indian IT shares after Nasdaq moves -> results/round237/
make round238     # round 238: Indian pharma shares after the rupee weakens -> results/round238/
make round239     # round 239: Indian auto shares after oil falls -> results/round239/
make round240     # round 240: FMCG shares against the Nifty after fear -> results/round240/
make round241     # round 241: buying stock futures after news of a dividend increase -> results/round241/
make round242     # round 242: dividend increase news, held for six months or a year -> results/round242/
make round243     # round 243: selling stock futures after news of an acquisition -> results/round243/
make round244     # round 244: buying stock futures after news of a demerger -> results/round244/
make round245     # round 245: selling stock futures after news of a default or insolvency -> results/round245/
make round246     # round 246: buying stock futures after news of a stock split or bonus issue -> results/round246/
make round247     # round 247: selling index straddles across RBI policy days -> results/round247/
make round248     # round 248: selling stock straddles only outside results months -> results/round248/
make round249     # round 249: selling index straddles across US Federal Reserve announcements -> results/round249/
make real-figures # the core models on real AAPL -> results/real/aapl.json, docs/figures/aapl_*.png
make figures      # the simulated test bed -> results/synthetic.json, docs/figures/synthetic_*.png
make bench        # results/benchmarks.{json,md}
make notebooks    # execute notebooks/*.ipynb in place
```

`python scripts/report_tables.py --readme README.md` refreshes every results table in this file from the JSON.

---

## Contents

- [Architecture](#architecture)
- [What is modelled](#what-is-modelled)
- [Results on real Nasdaq data](#results-on-real-nasdaq-data)
- [Can it make money? A pre-registered strategy test](#can-it-make-money-a-pre-registered-strategy-test)
- [Round 2: more days, more ideas, the same test](#round-2-more-days-more-ideas-the-same-test)
- [Round 3: daily data since 1926, 6,700 unseen days](#round-3-daily-data-since-1926-6700-unseen-days)
- [The near miss outside the US: 21 country markets](#the-near-miss-outside-the-us-21-country-markets)
- [Round 4: Europe, Japan and Asia Pacific, 20 unseen years](#round-4-europe-japan-and-asia-pacific-20-unseen-years)
- [The closest rule on real funds](#the-closest-rule-on-real-funds)
- [Round 5: India, fourteen ideas on Nifty futures](#round-5-india-fourteen-ideas-on-nifty-futures)
- [Round 6: Indian sectors and midcaps](#round-6-indian-sectors-and-midcaps)
- [Round 7: selling Nifty options](#round-7-selling-nifty-options)
- [Round 8: picking Indian stocks](#round-8-picking-indian-stocks)
- [Round 9: the hedged straddle on Bank Nifty and weekly options](#round-9-the-hedged-straddle-on-bank-nifty-and-weekly-options)
- [Round 10: what India's stock futures and options say about the shares](#round-10-what-indias-stock-futures-and-options-say-about-the-shares)
- [Round 11: does the build-up rule work backwards?](#round-11-does-the-build-up-rule-work-backwards)
- [Round 12: selling option premium on Indian stocks](#round-12-selling-option-premium-on-indian-stocks)
- [Round 13: the same straddles, traded less](#round-13-the-same-straddles-traded-less)
- [Round 14: who holds Nifty futures](#round-14-who-holds-nifty-futures)
- [Round 15: three stock-futures signals from the shares' own past](#round-15-three-stock-futures-signals-from-the-shares-own-past)
- [Round 16: betting against beta, held at a beta of one](#round-16-betting-against-beta-held-at-a-beta-of-one)
- [Round 17: the same calendar month, a year or more ago](#round-17-the-same-calendar-month-a-year-or-more-ago)
- [Round 18: an unusual burst of trading](#round-18-an-unusual-burst-of-trading)
- [Round 19: sell the shares nobody is trading, buy the ones everyone is](#round-19-sell-the-shares-nobody-is-trading-buy-the-ones-everyone-is)
- [Round 20: sell the neglected stock futures, buy Nifty](#round-20-sell-the-neglected-stock-futures-buy-nifty)
- [Round 21: the moon](#round-21-the-moon)
- [Round 22: the moon study's own rule, tested once](#round-22-the-moon-studys-own-rule-tested-once)
- [Round 23: momentum that came in small steps](#round-23-momentum-that-came-in-small-steps)
- [Round 24: last month's winners, tested once](#round-24-last-months-winners-tested-once)
- [Round 25: shares that lagged their usual companions](#round-25-shares-that-lagged-their-usual-companions)
- [Round 26: rising delivery against falling delivery](#round-26-rising-delivery-against-falling-delivery)
- [Round 27: round 26's delivery rule, tested once](#round-27-round-26s-delivery-rule-tested-once)
- [Round 28: shares that rise overnight](#round-28-shares-that-rise-overnight)
- [Round 29: how much of each stock future was rolled over](#round-29-how-much-of-each-stock-future-was-rolled-over)
- [Round 30: shares that are hard to trade](#round-30-shares-that-are-hard-to-trade)
- [Round 31: shares near their 52-week high](#round-31-shares-near-their-52-week-high)
- [Round 32: option volatility across expiries](#round-32-option-volatility-across-expiries)
- [Round 33: Nifty before Fed announcements](#round-33-nifty-before-fed-announcements)
- [Round 34: Bank Nifty before RBI announcements](#round-34-bank-nifty-before-rbi-announcements)
- [Round 35: shares added to the Nifty 50](#round-35-shares-added-to-the-nifty-50)
- [Round 36: shares entering the F&O ban](#round-36-shares-entering-the-fo-ban)
- [Round 37: shares dropped from the Nifty 50](#round-37-shares-dropped-from-the-nifty-50)
- [Round 38: long-term losers](#round-38-long-term-losers)
- [Round 39: long-term winners](#round-39-long-term-winners)
- [Round 40: after a split or bonus issue](#round-40-after-a-split-or-bonus-issue)
- [Rounds 41 and 42: stock futures against their share](#rounds-41-and-42-stock-futures-against-their-share)
- [Round 43: how much a stock's futures trade against its share](#round-43-how-much-a-stocks-futures-trade-against-its-share)
- [Round 44: the futures' gap taken at the close where the book trades](#round-44-the-futures-gap-taken-at-the-close-where-the-book-trades)
- [Round 45: shares added to the Nifty Next 50](#round-45-shares-added-to-the-nifty-next-50)
- [Round 46: residual momentum](#round-46-residual-momentum)
- [Round 47: residual momentum in stock futures](#round-47-residual-momentum-in-stock-futures)
- [Round 48: pairs trading in stock futures](#round-48-pairs-trading-in-stock-futures)
- [Round 49: residual reversal in stock futures](#round-49-residual-reversal-in-stock-futures)
- [Round 50: four stock-futures signals combined](#round-50-four-stock-futures-signals-combined)
- [Round 51: selling index options on their last day](#round-51-selling-index-options-on-their-last-day)
- [Round 52: plain momentum in stock futures](#round-52-plain-momentum-in-stock-futures)
- [Round 53: rotating among the futures signals](#round-53-rotating-among-the-futures-signals)
- [Round 54: shares in the month they usually pay a dividend](#round-54-shares-in-the-month-they-usually-pay-a-dividend)
- [Round 55: weights learned from past months](#round-55-weights-learned-from-past-months)
- [Round 56: switching among Indian ETFs and gold](#round-56-switching-among-indian-etfs-and-gold)
- [Round 57: index prices pulled toward max pain](#round-57-index-prices-pulled-toward-max-pain)
- [Round 58: index futures away from max pain](#round-58-index-futures-away-from-max-pain)
- [Round 59: stock futures and max pain](#round-59-stock-futures-and-max-pain)
- [Round 60: away from max pain with fewer shares](#round-60-away-from-max-pain-with-fewer-shares)
- [Round 61: the month's winners on the last day](#round-61-the-months-winners-on-the-last-day)
- [Round 62: four weak edges held together](#round-62-four-weak-edges-held-together)
- [Round 63: changes in call and put implied volatility](#round-63-changes-in-call-and-put-implied-volatility)
- [Round 64: realised volatility against implied volatility](#round-64-realised-volatility-against-implied-volatility)
- [Round 65: idiosyncratic volatility in stock futures](#round-65-idiosyncratic-volatility-in-stock-futures)
- [Round 66: three classic signals on eleven years of stock futures](#round-66-three-classic-signals-on-eleven-years-of-stock-futures)
- [Round 67: put skew and futures carry on eleven years](#round-67-put-skew-and-futures-carry-on-eleven-years)
- [Round 68: the put-call ratio and frog in the pan on eleven years](#round-68-the-put-call-ratio-and-frog-in-the-pan-on-eleven-years)
- [Round 69: same-month seasonality and long-term reversal](#round-69-same-month-seasonality-and-long-term-reversal)
- [Round 70: futures volume shocks and open-interest growth](#round-70-futures-volume-shocks-and-open-interest-growth)
- [Round 71: residual momentum and intermediate momentum](#round-71-residual-momentum-and-intermediate-momentum)
- [Round 72: downside beta and coskewness](#round-72-downside-beta-and-coskewness)
- [Round 73: basis momentum in stock futures](#round-73-basis-momentum-in-stock-futures)
- [Round 74: price acceleration and return skewness](#round-74-price-acceleration-and-return-skewness)
- [Round 75: futures churn and news-day drift](#round-75-futures-churn-and-news-day-drift)
- [Round 76: dear against cheap stock futures](#round-76-dear-against-cheap-stock-futures)
- [Round 77: timing the index from futures and options positioning](#round-77-timing-the-index-from-futures-and-options-positioning)
- [Round 78: short-term reversal in stock futures](#round-78-short-term-reversal-in-stock-futures)
- [Round 79: timing the Nifty from who holds index futures](#round-79-timing-the-nifty-from-who-holds-index-futures)
- [Round 80: following clients' index futures positioning](#round-80-following-clients-index-futures-positioning)
- [Round 81: what option trading says about the share](#round-81-what-option-trading-says-about-the-share)
- [Round 82: slow-reacting shares and erratic trading](#round-82-slow-reacting-shares-and-erratic-trading)
- [Round 83: shares new to the F&O segment](#round-83-shares-new-to-the-fo-segment)
- [Round 84: timing the Nifty with the variance risk premium](#round-84-timing-the-nifty-with-the-variance-risk-premium)
- [Round 85: timing the Nifty with its option smile](#round-85-timing-the-nifty-with-its-option-smile)
- [Round 86: oil and the dollar as leading signs for the Nifty](#round-86-oil-and-the-dollar-as-leading-signs-for-the-nifty)
- [Round 87: rollover and build-up in each stock future](#round-87-rollover-and-build-up-in-each-stock-future)
- [Round 88: a learned combination of the stock-futures scores](#round-88-a-learned-combination-of-the-stock-futures-scores)
- [Round 89: last fortnight's winners, held for a month](#round-89-last-fortnights-winners-held-for-a-month)
- [Round 90: the index futures' premium as a crowding sign](#round-90-the-index-futures-premium-as-a-crowding-sign)
- [Round 91: timing the Nifty with how closely its stocks move together](#round-91-timing-the-nifty-with-how-closely-its-stocks-move-together)
- [Round 92: futures open interest against share trading](#round-92-futures-open-interest-against-share-trading)
- [Round 93: following foreign investors' monthly flows](#round-93-following-foreign-investors-monthly-flows)
- [Round 94: timing the Nifty with the world's news about India](#round-94-timing-the-nifty-with-the-worlds-news-about-india)
- [Round 95: timing the Nifty with US Treasury yields](#round-95-timing-the-nifty-with-us-treasury-yields)
- [Round 96: attention on Wikipedia](#round-96-attention-on-wikipedia)
- [Round 97: company news from GDELT](#round-97-company-news-from-gdelt)
- [Round 98: fading retail enthusiasm](#round-98-fading-retail-enthusiasm)
- [Round 99: big moves with and without news](#round-99-big-moves-with-and-without-news)
- [Round 100: selling options on shares in the news](#round-100-selling-options-on-shares-in-the-news)
- [Round 101: business-group spillovers](#round-101-business-group-spillovers)
- [Round 102: the slope of stock option volatility](#round-102-the-slope-of-stock-option-volatility)
- [Round 103: high dividend yield](#round-103-high-dividend-yield)
- [Round 104: shares linked in the news](#round-104-shares-linked-in-the-news)
- [Round 105: selling index straddles overnight](#round-105-selling-index-straddles-overnight)
- [Round 106: selling index straddles over weekends](#round-106-selling-index-straddles-over-weekends)
- [Round 107: uncertainty about a share's volatility](#round-107-uncertainty-about-a-shares-volatility)
- [Round 108: dividend growth](#round-108-dividend-growth)
- [Round 109: selling out-of-the-money stock strangles](#round-109-selling-out-of-the-money-stock-strangles)
- [Round 110: credit-rating news](#round-110-credit-rating-news)
- [Round 111: news with regulators and investigators](#round-111-news-with-regulators-and-investigators)
- [Round 112: speculative call buying](#round-112-speculative-call-buying)
- [Round 113: implied volatility against its own year](#round-113-implied-volatility-against-its-own-year)
- [Round 114: selling index straddles at the open of expiry day](#round-114-selling-index-straddles-at-the-open-of-expiry-day)
- [Round 115: expiry-day straddles on both indexes together](#round-115-expiry-day-straddles-on-both-indexes-together)
- [Round 116: physical momentum](#round-116-physical-momentum)
- [Round 117: news network degree](#round-117-news-network-degree)
- [Round 118: fading joint news coverage](#round-118-fading-joint-news-coverage)
- [Round 119: short index strangles in the last three days](#round-119-short-index-strangles-in-the-last-three-days)
- [Round 120: promoter deals and buybacks in the news](#round-120-promoter-deals-and-buybacks-in-the-news)
- [Round 121: buying stock futures after a large one-month fall](#round-121-buying-stock-futures-after-a-large-one-month-fall)
- [Round 122: timing the Nifty from who holds index options](#round-122-timing-the-nifty-from-who-holds-index-options)
- [Round 123: selling straddles where option buyers have kept losing](#round-123-selling-straddles-where-option-buyers-have-kept-losing)
- [Round 124: cash-and-carry on the dearest stock futures](#round-124-cash-and-carry-on-the-dearest-stock-futures)
- [Round 125: the dearest futures' carry, with the shares kept](#round-125-the-dearest-futures-carry-with-the-shares-kept)
- [Round 126: stocks on the edge of the market's network](#round-126-stocks-on-the-edge-of-the-markets-network)
- [Round 127: order wins in the news](#round-127-order-wins-in-the-news)
- [Round 128: brokers' upgrades and downgrades in the news](#round-128-brokers-upgrades-and-downgrades-in-the-news)
- [Round 129: buying after brokers' upgrades](#round-129-buying-after-brokers-upgrades)
- [Round 130: bonus issues and stock splits in the news](#round-130-bonus-issues-and-stock-splits-in-the-news)
- [Round 131: the overnight tug of war](#round-131-the-overnight-tug-of-war)
- [Round 132: rising against falling average trade size](#round-132-rising-against-falling-average-trade-size)
- [Round 133: the trend factor](#round-133-the-trend-factor)
- [Round 134: reversal among drifting shares](#round-134-reversal-among-drifting-shares)
- [Round 135: Nifty ETFs bought at a discount](#round-135-nifty-etfs-bought-at-a-discount)
- [Round 136: call against put open-interest growth](#round-136-call-against-put-open-interest-growth)
- [Round 137: selling new stock-futures entrants](#round-137-selling-new-stock-futures-entrants)
- [Round 138: timing the Nifty with cross-sectional tail risk](#round-138-timing-the-nifty-with-cross-sectional-tail-risk)
- [Round 139: the Nifty after low tail risk](#round-139-the-nifty-after-low-tail-risk)
- [Round 140: option-active stock futures in the expiry week](#round-140-option-active-stock-futures-in-the-expiry-week)
- [Round 141: selling option-active stock futures in the expiry week](#round-141-selling-option-active-stock-futures-in-the-expiry-week)
- [Round 142: option-active stock futures in the week after expiry](#round-142-option-active-stock-futures-in-the-week-after-expiry)
- [Round 143: option-quiet against option-active stock futures, held all month](#round-143-option-quiet-against-option-active-stock-futures-held-all-month)
- [Round 144: the tone of quarterly-results news](#round-144-the-tone-of-quarterly-results-news)
- [Round 145: drift after the price reaction to quarterly results](#round-145-drift-after-the-price-reaction-to-quarterly-results)
- [Round 146: peer momentum from return-based industries](#round-146-peer-momentum-from-return-based-industries)
- [Round 147: following proprietary desks in index futures](#round-147-following-proprietary-desks-in-index-futures)
- [Round 148: continuing overreaction](#round-148-continuing-overreaction)
- [Round 149: closes below the day's midpoint](#round-149-closes-below-the-days-midpoint)
- [Round 150: sensitivity to India VIX](#round-150-sensitivity-to-india-vix)
- [Round 151: salience theory](#round-151-salience-theory)
- [Round 152: timing the Nifty with return dispersion](#round-152-timing-the-nifty-with-return-dispersion)
- [Round 153: timing the Nifty with the 52-week and record highs](#round-153-timing-the-nifty-with-the-52-week-and-record-highs)
- [Round 154: the busy month a year ago](#round-154-the-busy-month-a-year-ago)
- [Round 155: liquidity risk](#round-155-liquidity-risk)
- [Round 156: shares that hold up when liquidity dries up](#round-156-shares-that-hold-up-when-liquidity-dries-up)
- [Round 157: late-day price pressure](#round-157-late-day-price-pressure)
- [Round 158: the trend in trading activity](#round-158-the-trend-in-trading-activity)
- [Round 159: slow reaction to the rupee](#round-159-slow-reaction-to-the-rupee)
- [Round 160: continuing overreaction in the 200 most traded shares](#round-160-continuing-overreaction-in-the-200-most-traded-shares)
- [Round 161: drift after the biggest trading day](#round-161-drift-after-the-biggest-trading-day)
- [Round 162: buying the biggest falls on heavy trading](#round-162-buying-the-biggest-falls-on-heavy-trading)
- [Round 163: selling stock futures after a day of very heavy trading](#round-163-selling-stock-futures-after-a-day-of-very-heavy-trading)
- [Round 164: buying shares with no day of heavy trading](#round-164-buying-shares-with-no-day-of-heavy-trading)
- [Round 165: timing the Nifty with policy uncertainty in the news](#round-165-timing-the-nifty-with-policy-uncertainty-in-the-news)
- [Round 166: selling stock futures after a jump on heavy trading](#round-166-selling-stock-futures-after-a-jump-on-heavy-trading)
- [Round 167: closes above the day's midpoint, ranked against beta](#round-167-closes-above-the-days-midpoint-ranked-against-beta)
- [Round 168: return kurtosis](#round-168-return-kurtosis)
- [Round 169: the call-put information ratio](#round-169-the-call-put-information-ratio)
- [Round 170: four weak fit-year signals combined](#round-170-four-weak-fit-year-signals-combined)
- [Round 171: the four weak signals combined, ranked against beta](#round-171-the-four-weak-signals-combined-ranked-against-beta)
- [Round 172: momentum ranked against beta](#round-172-momentum-ranked-against-beta)
- [Round 173: momentum in a book with equal betas on both sides](#round-173-momentum-in-a-book-with-equal-betas-on-both-sides)
- [Round 174: reversal within return-based industries](#round-174-reversal-within-return-based-industries)
- [Round 175: timing the Nifty with the market's delivery share](#round-175-timing-the-nifty-with-the-markets-delivery-share)
- [Round 176: timing the Nifty with market turnover](#round-176-timing-the-nifty-with-market-turnover)
- [Round 177: timing the Nifty with average skewness](#round-177-timing-the-nifty-with-average-skewness)
- [Round 178: timing the Nifty with average stock variance](#round-178-timing-the-nifty-with-average-stock-variance)
- [Round 179: daytime reversal](#round-179-daytime-reversal)
- [Round 180: timing the Nifty with its overnight returns](#round-180-timing-the-nifty-with-its-overnight-returns)
- [Round 181: following domestic institutions in index futures](#round-181-following-domestic-institutions-in-index-futures)
- [Round 182: foreign investors' stock futures positions as a market signal](#round-182-foreign-investors-stock-futures-positions-as-a-market-signal)
- [Round 183: following foreign investors' daily flows into Indian shares](#round-183-following-foreign-investors-daily-flows-into-indian-shares)
- [Round 184: buying the tax year's biggest losers](#round-184-buying-the-tax-years-biggest-losers)
- [Round 185: shares that close locked at their upper price limit](#round-185-shares-that-close-locked-at-their-upper-price-limit)
- [Round 186: locked upper closes, with a 5-purchase data check](#round-186-locked-upper-closes-with-a-5-purchase-data-check)
- [Round 187: buying shares after a close locked at their lower price limit](#round-187-buying-shares-after-a-close-locked-at-their-lower-price-limit)
- [Round 188: a learned map from last month's daily returns](#round-188-a-learned-map-from-last-months-daily-returns)
- [Round 189: timing the Nifty with the market's share of locked upper closes](#round-189-timing-the-nifty-with-the-markets-share-of-locked-upper-closes)
- [Round 190: fading foreign investors' daily flows, held longer](#round-190-fading-foreign-investors-daily-flows-held-longer)
- [Round 191: fading only extreme weeks of foreign investors' daily flows](#round-191-fading-only-extreme-weeks-of-foreign-investors-daily-flows)
- [Round 192: long-term winners in stock futures](#round-192-long-term-winners-in-stock-futures)
- [Round 193: timing the Nifty with fear abroad (the US VIX)](#round-193-timing-the-nifty-with-fear-abroad-the-us-vix)
- [Round 194: dear-looking against cheap-looking share prices in stock futures](#round-194-dear-looking-against-cheap-looking-share-prices-in-stock-futures)
- [Round 195: the Supertrend rule on Nifty futures](#round-195-the-supertrend-rule-on-nifty-futures)
- [Round 196: the 2-day RSI pullback rule on Nifty futures](#round-196-the-2-day-rsi-pullback-rule-on-nifty-futures)
- [Round 197: long-term winners against their return-based industry](#round-197-long-term-winners-against-their-return-based-industry)
- [Round 198: timing the Nifty with market breadth](#round-198-timing-the-nifty-with-market-breadth)
- [Round 199: market breadth, with a floor of 5,000 share-days](#round-199-market-breadth-with-a-floor-of-5000-share-days)
- [Round 200: the quarter's losers in the first week of the next quarter](#round-200-the-quarters-losers-in-the-first-week-of-the-next-quarter)
- [Round 201: the month's losers in stock futures over the first week of the next month](#round-201-the-months-losers-in-stock-futures-over-the-first-week-of-the-next-month)
- [Round 202: the quarter's losers, held for two weeks or a month](#round-202-the-quarters-losers-held-for-two-weeks-or-a-month)
- [Round 203: the quarter's losers among all liquid NSE shares, over the next quarter's first week](#round-203-the-quarters-losers-among-all-liquid-nse-shares-over-the-next-quarters-first-week)
- [Round 204: timing the Nifty with foreign investors' daily bond flows](#round-204-timing-the-nifty-with-foreign-investors-daily-bond-flows)
- [Round 205: timing the Nifty with foreign buying of new issues](#round-205-timing-the-nifty-with-foreign-buying-of-new-issues)
- [Round 206: timing the Nifty with the number of new listings](#round-206-timing-the-nifty-with-the-number-of-new-listings)
- [Round 207: timing the Nifty with the rupee's last month](#round-207-timing-the-nifty-with-the-rupees-last-month)
- [Round 208: timing the Nifty with implied correlation](#round-208-timing-the-nifty-with-implied-correlation)
- [Round 209: implied correlation, carried over days with no file](#round-209-implied-correlation-carried-over-days-with-no-file)
- [Round 210: selling stock futures after equity-raising news](#round-210-selling-stock-futures-after-equity-raising-news)
- [Round 211: timing the Nifty with the tone of all quarterly-results news](#round-211-timing-the-nifty-with-the-tone-of-all-quarterly-results-news)
- [Round 212: India against emerging markets, as a sign for the Nifty](#round-212-india-against-emerging-markets-as-a-sign-for-the-nifty)
- [Round 213: India against emerging markets, turned round](#round-213-india-against-emerging-markets-turned-round)
- [Round 214: timing the Nifty with the US yield curve](#round-214-timing-the-nifty-with-the-us-yield-curve)
- [Round 215: timing the Nifty with the copper-to-gold ratio](#round-215-timing-the-nifty-with-the-copper-to-gold-ratio)
- [Round 216: timing the Nifty with US credit](#round-216-timing-the-nifty-with-us-credit)
- [Round 217: selling stock futures after news of a top officer or director leaving](#round-217-selling-stock-futures-after-news-of-a-top-officer-or-director-leaving)
- [Round 218: selling stock futures after news of capacity expansion](#round-218-selling-stock-futures-after-news-of-capacity-expansion)
- [Round 219: the skew premium in Nifty options](#round-219-the-skew-premium-in-nifty-options)
- [Round 220: selling the front of the Nifty volatility curve](#round-220-selling-the-front-of-the-nifty-volatility-curve)
- [Round 221: the Nifty calendar spread, each leg at its own at-the-money strike](#round-221-the-nifty-calendar-spread-each-leg-at-its-own-at-the-money-strike)
- [Round 222: prospect theory value in stock futures](#round-222-prospect-theory-value-in-stock-futures)
- [Round 223: the Nifty skew premium, three months at a time](#round-223-the-nifty-skew-premium-three-months-at-a-time)
- [Round 224: the skew premium in Bank Nifty options](#round-224-the-skew-premium-in-bank-nifty-options)
- [Round 225: buying stock futures in the month their results are due](#round-225-buying-stock-futures-in-the-month-their-results-are-due)
- [Round 226: the Nifty and Bank Nifty skew premiums held together](#round-226-the-nifty-and-bank-nifty-skew-premiums-held-together)
- [Round 227: following foreign investors into sectors](#round-227-following-foreign-investors-into-sectors)
- [Round 228: following foreign investors into sectors, 2016 to 2020](#round-228-following-foreign-investors-into-sectors-2016-to-2020)
- [Round 229: three fit-year near misses held together](#round-229-three-fit-year-near-misses-held-together)
- [Round 230: timing the Nifty with foreign investors' bond buying](#round-230-timing-the-nifty-with-foreign-investors-bond-buying)
- [Round 231: Wikipedia views of Indian companies before Nifty moves](#round-231-wikipedia-views-of-indian-companies-before-nifty-moves)
- [Round 232: the Nifty in results season](#round-232-the-nifty-in-results-season)
- [Round 233: Wikipedia views of the Indian market's own pages before Nifty moves](#round-233-wikipedia-views-of-the-indian-markets-own-pages-before-nifty-moves)
- [Round 234: Indian metal shares after copper moves](#round-234-indian-metal-shares-after-copper-moves)
- [Round 235: the Nifty Next 50 against the Nifty after foreign selling](#round-235-the-nifty-next-50-against-the-nifty-after-foreign-selling)
- [Round 236: midcaps against the Nifty after fear](#round-236-midcaps-against-the-nifty-after-fear)
- [Round 237: Indian IT shares after Nasdaq moves](#round-237-indian-it-shares-after-nasdaq-moves)
- [Round 238: Indian pharma shares after the rupee weakens](#round-238-indian-pharma-shares-after-the-rupee-weakens)
- [Round 239: Indian auto shares after oil falls](#round-239-indian-auto-shares-after-oil-falls)
- [Round 240: FMCG shares against the Nifty after fear](#round-240-fmcg-shares-against-the-nifty-after-fear)
- [Round 241: buying stock futures after news of a dividend increase](#round-241-buying-stock-futures-after-news-of-a-dividend-increase)
- [Round 242: dividend increase news, held for six months or a year](#round-242-dividend-increase-news-held-for-six-months-or-a-year)
- [Round 243: selling stock futures after news of an acquisition](#round-243-selling-stock-futures-after-news-of-an-acquisition)
- [Round 244: buying stock futures after news of a demerger](#round-244-buying-stock-futures-after-news-of-a-demerger)
- [Round 245: selling stock futures after news of a default or insolvency](#round-245-selling-stock-futures-after-news-of-a-default-or-insolvency)
- [Round 246: buying stock futures after news of a stock split or bonus issue](#round-246-buying-stock-futures-after-news-of-a-stock-split-or-bonus-issue)
- [Round 247: selling index straddles across RBI policy days](#round-247-selling-index-straddles-across-rbi-policy-days)
- [Round 248: selling stock straddles only outside results months](#round-248-selling-stock-straddles-only-outside-results-months)
- [Round 249: selling index straddles across US Federal Reserve announcements](#round-249-selling-index-straddles-across-us-federal-reserve-announcements)
- [Round 250: liquid shares held only during the session, picked by a model trained on earlier years](#round-250-liquid-shares-held-only-during-the-session-picked-by-a-model-trained-on-earlier-years)
- [Round 251: a weekly book of stock futures picked by a model trained on earlier years](#round-251-a-weekly-book-of-stock-futures-picked-by-a-model-trained-on-earlier-years)
- [Round 252: round 251 with days that have no F&O file filled from the shares](#round-252-round-251-with-days-that-have-no-fo-file-filled-from-the-shares)
- [Round 253: a monthly book of stock futures picked by a model trained on twelve years of shares](#round-253-a-monthly-book-of-stock-futures-picked-by-a-model-trained-on-twelve-years-of-shares)
- [Round 254: switching to an ETF that trades cheap against others tracking the same thing](#round-254-switching-to-an-etf-that-trades-cheap-against-others-tracking-the-same-thing)
- [Round 255: four retail breakout setups on the Nifty and Bank Nifty, traded within the session](#round-255-four-retail-breakout-setups-on-the-nifty-and-bank-nifty-traded-within-the-session)
- [Round 256: four retail swing-trading indicators on the Nifty future](#round-256-four-retail-swing-trading-indicators-on-the-nifty-future)
- [Round 257: Connors RSI(2) and Supertrend on every stock future](#round-257-connors-rsi2-and-supertrend-on-every-stock-future)
- [Round 258: riding new listings after a strong first day](#round-258-riding-new-listings-after-a-strong-first-day)
- [Round 259: "open equals high" and "open equals low" on stock futures](#round-259-open-equals-high-and-open-equals-low-on-stock-futures)
- [Round 260: Donchian breakouts and Bollinger Band reversals on every stock future](#round-260-donchian-breakouts-and-bollinger-band-reversals-on-every-stock-future)
- [Round 261: four intraday setups on minute bars of the Nifty and Bank Nifty futures](#round-261-four-intraday-setups-on-minute-bars-of-the-nifty-and-bank-nifty-futures)
- [Round 262: the 9:20 short straddle on Nifty and Bank Nifty options](#round-262-the-920-short-straddle-on-nifty-and-bank-nifty-options)
- [Round 263: "hero-zero" option buying on Nifty expiry afternoons](#round-263-hero-zero-option-buying-on-nifty-expiry-afternoons)
- [Round 264: trading the Nifty for the day on the morning put-call ratio](#round-264-trading-the-nifty-for-the-day-on-the-morning-put-call-ratio)
- [Rounds 265 and 266: option skew and early option volume as signals for the Nifty](#rounds-265-and-266-option-skew-and-early-option-volume-as-signals-for-the-nifty)
- [Rounds 267 to 269: dealer gamma, F&O exclusions and expiry-week option unwinds](#rounds-267-to-269-dealer-gamma-fo-exclusions-and-expiry-week-option-unwinds)
- [Rounds 270 and 271: hedged stock straddles by idiosyncratic volatility, and IPO anchor unlocks](#rounds-270-and-271-hedged-stock-straddles-by-idiosyncratic-volatility-and-ipo-anchor-unlocks)
- [Rounds 272 and 273: smart-beta index changes and the share of lottery calls](#rounds-272-and-273-smart-beta-index-changes-and-the-share-of-lottery-calls)
- [Round 274: share lending demand in stock futures](#round-274-share-lending-demand-in-stock-futures)
- [Round 275: Sovereign Gold Bonds bought at a discount before redemption](#round-275-sovereign-gold-bonds-bought-at-a-discount-before-redemption)
- [Crypto round C1: four trend filters on Bitcoin](#crypto-round-c1-four-trend-filters-on-bitcoin)
- [Crypto round C2: weekends, dips, the turn of the month, the halving cycle and RSI 2 on Bitcoin](#crypto-round-c2-weekends-dips-the-turn-of-the-month-the-halving-cycle-and-rsi-2-on-bitcoin)
- [Crypto round C3: volatility-managed Bitcoin, Bitcoin-Ether rotation and weekdays only](#crypto-round-c3-volatility-managed-bitcoin-bitcoin-ether-rotation-and-weekdays-only)
- [Crypto round C4: Bitcoin held into scheduled Fed announcements](#crypto-round-c4-bitcoin-held-into-scheduled-fed-announcements)
- [Crypto round C5: Wikipedia attention spikes and an Ether catch-up](#crypto-round-c5-wikipedia-attention-spikes-and-an-ether-catch-up)
- [Crypto rounds C6 to C8: momentum and low volatility across Binance coins](#crypto-rounds-c6-to-c8-momentum-and-low-volatility-across-binance-coins)
- [Crypto round C9: buying new USDT listings on Binance](#crypto-round-c9-buying-new-usdt-listings-on-binance)
- [Crypto rounds C10 to C11: reversal, volume shocks and altcoin season across Binance coins](#crypto-rounds-c10-to-c11-reversal-volume-shocks-and-altcoin-season-across-binance-coins)
- [Crypto rounds C12 to C15: funding rates on Binance perpetuals](#crypto-rounds-c12-to-c15-funding-rates-on-binance-perpetuals)
- [Crypto rounds C16 to C17: shorting new perpetuals, and one perpetuals ensemble](#crypto-rounds-c16-to-c17-shorting-new-perpetuals-and-one-perpetuals-ensemble)
- [Crypto round C18: buying after a leverage flush](#crypto-round-c18-buying-after-a-leverage-flush)
- [Crypto rounds C19 to C22: futures basis, two margin pools and on-chain value](#crypto-rounds-c19-to-c22-futures-basis-two-margin-pools-and-on-chain-value)
- [The core models on real AAPL](#the-core-models-on-real-aapl)
- [The simulated test bed](#the-simulated-test-bed)
- [Benchmarks](#benchmarks)
- [Correctness: invariants and tests](#correctness-invariants-and-tests)
- [Data](#data)
- [Notebooks](#notebooks)
- [Limitations](#limitations)
- [Layout](#layout)
- [References](#references)

---

## Architecture

```
             Nasdaq TotalView-ITCH 5.0 (.gz)              Hawkes generator (documented, seeded)
                         |                                            |
             itch.cpp  zlib stream, big-endian,             synthetic.cpp  Ogata thinning drives a
             length-framed decode, symbol filter            real MatchingEngine (6 event types)
                         |                                            |
                         +---------------> Event stream <-------------+
                                  48-byte records (.tfev)
                                           |
                                  replay.cpp  Replayer
                     OrderBook (price-time FIFO per level, std::map of levels,
                     open-addressing id map)  +  invariant audit  +  96-byte tape
                     (queue ahead, level depth, best prices, flags per message)
                                           |
     +-----------------+-----------------+-+---------------+-----------------+-----------------+
     |                 |                 |                 |                 |                 |
 features.cpp     hawkes.cpp       hawkes_sumexp.cpp  queue_reactive.cpp  backtest.cpp     execution.cpp
 clock grid:      exponential      K decays per pair  HLR 2015 model I:   virtual orders   schedules walk
 10-level book,   kernels,         (power-law proxy), state-dependent     in the real      the replayed
 multi-level OFI, O(N D^2) MLE     O(N D^2 K) MLE     intensities, size   queue: latency,  depth
 market-order     + gradient,      + gradient,        resampling, role-   fees, rebates;
 signs, mids      Ogata sim.       simulation         split refills       Symmetric, AS,
     |                 |                 |                 |              GLFT, MicroPrice
     +-----------------+-----------------+-------+---------+-----------------+-----------------+
                                                 |
                                   bindings/module.cpp  pybind11, GIL released,
                                   records as NumPy structured arrays
                                                 |
                           python/tickforge   (typed, mypy --strict)
     microstructure: OFI (CKS, Xu et al., integrated), micro-price, sign ACF, response,
                     propagator, TSRV, realised kernel          survival: Kaplan-Meier, Aalen-Johansen
     hawkes: exponential and sum-of-exponentials MLE, time-rescaling tests
     queue_reactive: calibration from the tape     execution: Almgren-Chriss, transient impact
     quoting: exact GLFT      forecast: leak-free datasets      data: one-command ITCH fetch
```

The hot path (decode, book updates, replay, feature grids, likelihoods, simulation, backtest) is C++20 compiled with `-O3`, `-Wall -Wextra -Wconversion -Werror` in CI, and run under ASan/UBSan in a separate CI job. Python orchestrates: fitting, calibration, statistics and plots. C++ records cross into Python as NumPy structured arrays (inputs are read in place, outputs copied once), and their dtypes are checked against the C++ layouts in a test.

---

## What is modelled

### 1. The book

Each price level is an intrusive FIFO of orders; levels live in an ordered map per side; order ids resolve through an open-addressing hash map. Adds, executions, cancels, deletes and replaces are applied exactly as ITCH specifies (a replace loses time priority). For each message the replayer records, among other things, the visible shares **ahead** of the touched order in its queue, which is what the backtests, the survival study and the queue-reactive calibration use. `features.cpp` samples the book on a clock grid (10 levels a side) and accumulates order flow between grid points, so every feature at time $t$ depends only on messages strictly before $t$.

### 2. Order flow as a multivariate Hawkes process

Events at the touch are reduced to six marks: market buy, market sell, limit bid, limit ask, cancel bid, cancel ask. Their intensities are

$$
\lambda_i(t) = \mu_i + \sum_{j=1}^{D} \sum_{t^j_k < t} \phi_{ij}(t - t^j_k).
$$

**Exponential kernels**, $\phi_{ij}(t) = \alpha_{ij} e^{-\beta_{ij} t}$, give the log-likelihood on $[0, T]$

$$
\log L = \sum_{i}\Big(\sum_{k} \log \lambda_i(t^i_k) - \mu_i T - \sum_j \frac{\alpha_{ij}}{\beta_{ij}} \sum_{t^j_k \le T} \big(1 - e^{-\beta_{ij}(T - t^j_k)}\big)\Big).
$$

The excitation sums are carried forward with the Ozaki recursion $R_{ij}(k) = e^{-\beta_{ij}\Delta t}\,(R_{ij}(k-1) + \mathbb{1}[\text{mark}_{k-1} = j])$, so the likelihood and its exact gradient cost $O(ND^2)$ rather than $O(N^2)$. Fitting maximises over log-parameters with L-BFGS-B; the decay can be shared, per target, or a full matrix.

**Sum-of-exponentials kernels** (Bacry, Mastromatteo & Muzy 2015) fix a grid of decays $\beta_1 < \dots < \beta_K$ spanning several orders of magnitude (0.1/s to 10,000/s by default) and fit only the weights:

$$
\phi_{ij}(t) = \sum_{k=1}^{K} a_{ijk}\, \beta_k e^{-\beta_k t}, \qquad \|\phi_{ij}\| = \sum_k a_{ijk}.
$$

With the decays fixed the log-likelihood is concave in $(\mu, a)$, a mixture over time scales approximates the power-law kernels found in real order flow, and the same recursion gives $O(NKD^2)$ cost. The process is stationary when the spectral radius of the branching matrix $\|\phi\|$ is below 1; that radius is the fraction of events triggered by earlier events. Goodness of fit uses the time-rescaling theorem: compensator increments are i.i.d. Exp(1) under the true model, tested with Kolmogorov-Smirnov.

### 3. Order-flow imbalance

Between grid points, the order-flow imbalance at level $m$ (Cont, Kukanov & Stoikov 2014) adds the change in bid depth and subtracts the change in ask depth, with the usual case split when the price moves:

$$
e_n^{(m)} = \mathbb{1}[P^b_n \ge P^b_{n-1}] q^b_n - \mathbb{1}[P^b_n \le P^b_{n-1}] q^b_{n-1} - \mathbb{1}[P^a_n \le P^a_{n-1}] q^a_n + \mathbb{1}[P^a_n \ge P^a_{n-1}] q^a_{n-1}.
$$

Each level is divided by its average depth (Xu, Gould & Howison 2019). Three regressions of the 1 s mid change on these flows are compared: level 1 alone, all 10 levels by OLS, and the **integrated OFI** of Cont, Cucuringu & Zhang (2023), the first principal component of the normalised levels with weights scaled to sum to one. CKS predict the price impact coefficient $\beta$ to scale like one over the depth at the touch, which is checked window by window.

### 4. The micro-price

Stoikov (2018) defines the fair price as the limit of expected future mids given the current state, here (spread in ticks, level-1 imbalance bucket $I = Q^b/(Q^b+Q^a)$). With $Q$ the transition matrix between states without a mid move, $T$ the one with a move, and $R$ the distribution of the move $K$,

$$
G^1 = (I - Q)^{-1} R K, \qquad B = (I - Q)^{-1} T, \qquad P^{\text{micro}} = M + \sum_{i \ge 0} B^i G^1.
$$

The data are symmetrised so the adjustment is odd in the imbalance. It is scored on the held-out day against the mid and the imbalance-weighted mid $M + (I - \tfrac12)\,S$, both for the mid after its next change (what the theory predicts) and on a clock horizon (what a quoting policy experiences).

### 5. Long memory, propagators and transient impact

Market-order signs $\varepsilon_t$ are strongly autocorrelated, $C(\ell) = \mathbb{E}[\varepsilon_t \varepsilon_{t+\ell}] \sim \ell^{-\gamma}$ with $\gamma < 1$ (Bouchaud et al. 2004; Lillo & Farmer 2004). The exponent is fitted on log-binned averages, so the dense noisy tail does not dominate. If impact were permanent, prices would be predictable; the **propagator model** resolves this with a decaying kernel,

$$
m_{t+1} - m_t = \sum_{k \ge 0} g(k)\, \varepsilon_{t-k} + \text{noise}, \qquad G(\ell) = \sum_{k<\ell} g(k),
$$

estimated from the Toeplitz normal equations $\sum_k g(k) C(|j-k|) = \mathbb{E}[r_t \varepsilon_{t-j}]$ (Eisler, Bouchaud & Kockelkoren 2012). The fitted $g$ and the measured $C$ imply a response function $R(\ell) = \mathbb{E}[(m_{t+\ell} - m_t)\varepsilon_t]$, which is checked against the measured one.

The same decay drives **optimal execution under transient impact** (Obizhaeva & Wang 2013; Gatheral 2010; Alfonsi, Schied & Slynko 2012). Trading $v_i$ shares at times $t_i$ costs $\tfrac12 v^\top \Gamma v$ with $\Gamma_{ij} = G(|t_i - t_j|)$; when $\Gamma$ is positive definite (no price manipulation) the cost-minimising schedule is $v \propto \Gamma^{-1}\mathbf{1}$. Schedules optimal for an exponential and for a power-law decay, both fitted to the empirical propagator, are compared with TWAP, each scored under both kernels.

### 6. Volatility under microstructure noise

Sampling every mid change adds bid-ask bounce; sampling every 5 min throws data away. Two consistent estimators are implemented: the **two-scale realised variance** (Zhang, Mykland & Aït-Sahalia 2005), which averages $K$ subsampled sparse RVs and subtracts the bias estimated from the dense one,

$$
\widehat{\mathrm{TSRV}} = \Big(1 - \frac{\bar n}{n}\Big)^{-1}\Big(\overline{[Y,Y]}^{(K)} - \frac{\bar n}{n}[Y,Y]^{(\text{all})}\Big),
$$

and the **realised kernel** with a Parzen weight and the bandwidth rule of Barndorff-Nielsen, Hansen, Lunde & Shephard (2008). A volatility signature plot shows the bias they remove.

### 7. Fill-time survival with competing risks

An order added at the best price ends in a fill, a cancel (delete or replace), or the end of the window. Kaplan-Meier treats cancels as independent censoring and estimates "the fill probability if nobody ever cancelled", which nobody can observe: traders cancel precisely when a fill has become unlikely or toxic. The **Aalen-Johansen** cumulative incidence functions for the two competing risks are the observable quantities:

$$
F_{\text{fill}}(t) = \sum_{t_j \le t} \hat S(t_{j}^-)\,\frac{d^{\text{fill}}_j}{n_j}, \qquad \hat S(t) = \prod_{t_j \le t}\Big(1 - \frac{d^{\text{fill}}_j + d^{\text{cancel}}_j}{n_j}\Big).
$$

Both are estimated by quartile of the queue ahead at arrival, read off the replay tape.

### 8. The queue-reactive model

Huang, Lehalle & Rosenbaum (2015) model the best queues as birth-death processes whose limit, cancel and market-order intensities depend only on the queue's own size. Calibration reads the tape while the spread is one tick and estimates each intensity as count over time spent in each size bin (the Poisson MLE); event sizes are resampled per bin, as in Bodor & Carlier (2024). When a queue empties the price moves; with probability $\theta$ (estimated from the data) it moves towards the empty side, and the new queues are drawn from the empirical sizes after a move, either pooled or split by role (the queue that formed at the vacated price vs the one already standing). The simulated mid is compared with the data on moves per hour and the autocorrelation of move signs.

### 9. Market making

**Fill intensity.** A quote at distance $\delta$ from the mid is hit at rate $\lambda(\delta) = A e^{-k\delta}$; $A$ and $k$ are fitted from how deep each market order (a same-timestamp sweep) reached relative to the pre-trade mid.

**Avellaneda-Stoikov** reservation price and spread:

$$
r = s - q\gamma\sigma^2\tau, \qquad \delta^a + \delta^b = \gamma\sigma^2\tau + \tfrac{2}{\gamma}\ln\!\big(1 + \tfrac{\gamma}{k}\big).
$$

**Guéant-Lehalle-Fernandez-Tapia (GLFT)** with inventory bounded by $|q| \le Q$. With $\eta = A(1+\gamma/k)^{-(1+k/\gamma)}$ the value function reduces to the linear system $\partial_t v = M v$, $M$ tridiagonal with diagonal $\tfrac{k}{2}\gamma\sigma^2 q^2$ and off-diagonals $-\eta$, so $v(\tau) = e^{-M\tau}\mathbf{1}$ and

$$
\delta^b_q = \frac1k \ln\frac{v_q}{v_{q+1}} + \frac1\gamma\ln\!\Big(1+\frac\gamma k\Big), \qquad
\delta^a_q = \frac1k \ln\frac{v_q}{v_{q-1}} + \frac1\gamma\ln\!\Big(1+\frac\gamma k\Big).
$$

`GLFTExact` solves this with a symmetric eigendecomposition rescaled by $e^{w_{\min}\tau}$ (plain `expm` underflows for long horizons); the stationary quotes come from the eigenvector of the smallest eigenvalue. The C++ backtest uses the closed-form asymptotic approximation

$$
\delta^{b,a}_q \approx \frac1\gamma\ln\!\Big(1+\frac\gamma k\Big) \pm \Big(q \pm \tfrac12\Big)\sqrt{\frac{\sigma^2\gamma}{2kA}\Big(1+\frac\gamma k\Big)^{1+k/\gamma}}.
$$

**Micro-price quoting.** The `MicroPrice` policy places the same GLFT offsets around the micro-price, $\text{mid} + g^*(S, I)$, using the table fitted on the training day. With an `adverse_threshold` $\theta_a > 0$ it also pulls the threatened side: when $g^* \ge \theta_a$ it stops quoting the ask (the mid is about to tick up through it) and when $g^* \le -\theta_a$ it stops quoting the bid. This is a simple guard against adverse selection, the problem that Barzykin, Bergault, Guéant & Lemmel (2025) treat in a full optimal-quoting model. The threshold is chosen on the training day.

**The backtest.** Quotes are recomputed every 100 ms from information strictly before the decision time, sent with a fixed latency (100 µs by default), rounded away from the mid to the tick and clamped to be post-only. A resting virtual order joins behind every order already at its price; because the data is L3 and the ids ahead of us are known, it fills only after those shares have traded, and a cancel moves it forward only if that order was ahead. Fills earn a maker rebate; the position is liquidated with a taker order (paying the fee and walking the book) at the end. P&L is decomposed into spread capture, inventory revaluation, rebates and liquidation cost, and the identity is tested.

### 10. Optimal execution (Almgren-Chriss)

Selling $X$ shares over $T$ with temporary impact $h(v) = \epsilon\,\mathrm{sgn}(v) + \eta v$:

$$
x(t) = X\,\frac{\sinh(\kappa(T-t))}{\sinh(\kappa T)}, \qquad \kappa = \sqrt{\lambda\sigma^2/\eta},
$$

with the discrete-time expected cost and variance giving the efficient frontier. $\eta$ is fitted by walking the replayed book with market orders of increasing size, and each schedule (rounded to 100-share lots without changing the total) is then executed against the replayed depth from many start times.

### 11. Forecasting the next mid move

[`forecast.py`](python/tickforge/forecast.py) builds datasets on a 250 ms grid whose row $t$ uses only the book at $t$ and flows over intervals ending at $t$; the label is the sign of the mid change over the next 5 s (down, flat, up). Features are the spread, imbalance on each of 5 levels and cumulatively, depth at the touch, and the sums of level-1 and multi-level OFI, trade imbalance, returns and event counts over the last 1, 5, 20 and 60 rows; OFI is normalised by a running mean of depth, never a full-day one. Models are trained on 30 Jul and tested on 30 Aug: the class prior, logistic regressions, gradient boosting, an MLP, and a compact DeepLOB-style CNN-LSTM (Zhang, Zohren & Roberts 2019) on the raw 10-level book over the last 100 rows (25 s). The setup follows LOBCAST (Prata et al. 2023), whose benchmark found that every deep LOB model it tested lost significant performance on new data, and Wang (2025), which found on cryptocurrency order books that simpler models with better inputs match deep ones.

---

## Results on real Nasdaq data

Fit on 30 Jul 2019, held out 30 Aug 2019, 10:00 to 15:30 ET unless a table says otherwise. Source: `python scripts/real_studies.py`; every number is in [`results/real/studies.json`](results/real/studies.json).

### Replay audit

<!-- begin:audit -->
| Symbol, day | Messages | Visible executions | Hidden trades | Invariant violations | Shares conserved | Executions not at queue front |
| --- | ---: | ---: | ---: | ---: | --- | ---: |
| AAPL 30 Jul | 1,315,842 | 48,545 | 16,652 | 0 | yes | 359 (0.74%) |
| AAPL 30 Aug | 1,203,774 | 47,897 | 10,185 | 0 | yes | 87 (0.18%) |
| MSFT 30 Jul | 1,211,420 | 26,250 | 4,517 | 0 | yes | 50 (0.19%) |
| MSFT 30 Aug | 1,560,585 | 41,222 | 6,054 | 0 | yes | 134 (0.33%) |
| INTC 30 Jul | 815,481 | 19,947 | 2,909 | 0 | yes | 0 (0.00%) |
| INTC 30 Aug | 973,547 | 22,034 | 2,361 | 0 | yes | 122 (0.55%) |
| CSCO 30 Jul | 541,311 | 10,575 | 2,236 | 0 | yes | 24 (0.23%) |
| CSCO 30 Aug | 726,845 | 20,204 | 3,787 | 0 | yes | 25 (0.12%) |
<!-- end:audit -->

No message references an unknown order, executes more than is resting, crosses the book or goes back in time. "Hidden trades" are executions of non-displayed orders, which ITCH reports only as trades. The last column counts visible executions that did not hit the order at the front of its queue; on a strict price-time book this should be zero. The residual (0% to 0.74%) is not explained yet; the backtests do not depend on it, because they only let a virtual order fill once the shares ahead of it have traded.

### Order-flow imbalance

<!-- begin:ofi -->
| Symbol | Level 1, 30 Jul (fit) | Integrated, 30 Jul (fit) | 10 levels, 30 Jul (fit) | Level 1, 30 Aug (held out) | Integrated, 30 Aug (held out) | 10 levels, 30 Aug (held out) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| AAPL | 0.64 | 0.85 | 0.86 | 0.41 | 0.69 | 0.68 |
| MSFT | 0.70 | 0.93 | 0.93 | 0.64 | 0.84 | 0.85 |
| INTC | 0.69 | 0.95 | 0.96 | 0.73 | 0.95 | 0.97 |
| CSCO | 0.68 | 0.95 | 0.98 | 0.63 | 0.91 | 0.92 |
<!-- end:ofi -->

![OFI R² on the held-out day and CKS impact coefficient by window](docs/figures/real_ofi.png)

The fit is contemporaneous: OFI explains the price move over the same second, it does not predict the next one. Deeper levels add a lot (AAPL: 0.41 to 0.69 on the held-out day), the integrated OFI captures almost all of what 10 separate coefficients do with one number, and the coefficients carry over to a different day a month later. The right panel checks the CKS scaling: across half-hour windows $\beta$ varies by a factor of two or more, while $\beta$ times the mean depth at the touch stays mostly between 0.2 and 0.3 ticks.

### The micro-price

<!-- begin:microprice -->
| Symbol | Adjustment at top imbalance (ticks) | Mid changes scored | Weighted mid vs mid, next change | Micro-price vs mid, next change | Micro-price vs mid, 1 s ahead |
| --- | ---: | ---: | ---: | ---: | ---: |
| AAPL | +0.27 | 168,906 | +11.2% | -0.0% | +0.3% |
| MSFT | +0.44 | 195,606 | -1.1% | -3.4% | -1.9% |
| INTC | +0.53 | 197,854 | -5.1% | -4.9% | +31.9% |
| CSCO | +0.46 | 197,783 | -6.0% | -5.9% | +13.4% |
<!-- end:microprice -->

![Micro-price adjustment by imbalance and held-out error](docs/figures/real_microprice.png)

At full imbalance the fair price sits a quarter to a half tick away from the mid; the adjustment is monotone in the imbalance, nearly linear for INTC and steeper at the extremes for AAPL. On the held-out day it predicts the mid after its next change better than the mid for MSFT, INTC and CSCO (3% to 6% lower error) and no better for AAPL. On a fixed 1 s horizon it is worse for the large-tick names, INTC (+32%) and CSCO (+13%): most seconds end with no change at all, and then the mid itself is the right answer. The micro-price says where the price goes next, not where it is a second from now.

### Volatility under microstructure noise

<!-- begin:volatility -->
| Symbol | Mid changes | RV, every change | RV, 5 min | TSRV | Realised kernel |
| --- | ---: | ---: | ---: | ---: | ---: |
| AAPL | 51,057 | 9.4% | 12.1% | 11.2% | 11.0% |
| MSFT | 22,311 | 9.2% | 9.6% | 10.5% | 10.0% |
| INTC | 5,327 | 12.1% | 13.6% | 12.2% | 13.2% |
| CSCO | 3,094 | 8.5% | 7.8% | 7.8% | 9.6% |
<!-- end:volatility -->

![Volatility signature plot and estimator comparison](docs/figures/real_volatility.png)

Sampling every mid change gives the lowest estimate for AAPL (9.4% against 11.0% to 12.1% for the other three), and the signature plot shows the estimate moving with the sampling interval for every name. TSRV and the realised kernel agree to within one volatility point for AAPL, MSFT and INTC, using all the data instead of 66 five-minute returns; for CSCO, with only 3,094 mid changes, they differ by 1.8 points.

### Order-sign memory, response and propagator

<!-- begin:propagator -->
| Symbol | Market orders | C(1) | ACF exponent γ | R(1) ticks | R(300) ticks | G(1) ticks | G(300) ticks | Max fit error (ticks) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AAPL | 19,012 | 0.33 | 0.75 | 0.50 | 0.97 | 0.52 | 0.12 | 0.010 |
| MSFT | 10,334 | 0.37 | 0.36 | 0.46 | 1.05 | 0.47 | 0.20 | 0.015 |
| INTC | 5,636 | 0.49 | 0.26 | 0.28 | 1.26 | 0.27 | 0.16 | 0.037 |
| CSCO | 3,416 | 0.49 | 0.51 | 0.31 | 0.76 | 0.31 | 0.11 | 0.090 |
<!-- end:propagator -->

![Sign autocorrelation, response function and propagator](docs/figures/real_propagator.png)

Consecutive market-order signs have a correlation of 0.33 to 0.49, and it decays slowly. The response function keeps rising for 300 trades while the propagator $G$ falls by 40% to 77% over the same lags, so the impact of a single trade is transient and the long memory in signs is what keeps prices close to diffusive. The propagator fitted on one set of moments reproduces the measured response to within 0.01 ticks for AAPL and 0.09 for CSCO.

### Fill probability with competing risks

<!-- begin:survival -->
| Orders joining the best queue | Orders | 1 − KM at 10 s (biased) | Fill CIF at 10 s | Cancel CIF at 10 s |
| --- | ---: | ---: | ---: | ---: |
| AAPL, 0-100 sh ahead | 35,968 | 46% | 17% | 78% |
| AAPL, 100-200 sh ahead | 45,887 | 33% | 10% | 85% |
| AAPL, 200-348 sh ahead | 60,666 | 30% | 8% | 86% |
| AAPL, 348-17,092 sh ahead | 47,552 | 27% | 6% | 88% |
| INTC, 0-1,300 sh ahead | 40,203 | 22% | 8% | 80% |
| INTC, 1,300-2,282 sh ahead | 41,612 | 12% | 3% | 86% |
| INTC, 2,282-3,469 sh ahead | 40,905 | 9% | 2% | 88% |
| INTC, 3,469-33,863 sh ahead | 40,911 | 6% | 1% | 93% |
<!-- end:survival -->

![Kaplan-Meier vs Aalen-Johansen by queue position](docs/figures/real_survival.png)

Most orders at the touch are cancelled, not filled: within 10 s, 78% to 93% have gone. Kaplan-Meier overstates the fill probability by a factor of 2.7 to 4.5 across the AAPL quartiles and 2.8 to 6 for INTC. Fill probability falls steadily with the queue ahead, which is the quantity the backtests' queue model is built on.

### The queue-reactive model

<!-- begin:queue_reactive -->
| Symbol, day | θ | Moves/h, data | Moves/h, pooled refill | Moves/h, refill by role | Sign AC(1), data | pooled | by role |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| INTC 30 Jul | 0.68 | 253 | 107 | 106 | -0.05 | -0.04 | -0.27 |
| INTC 30 Aug | 0.75 | 295 | 135 | 136 | -0.13 | -0.01 | -0.32 |
| CSCO 30 Jul | 0.79 | 197 | 97 | 91 | -0.14 | -0.01 | -0.25 |
| CSCO 30 Aug | 0.73 | 341 | 163 | 153 | -0.10 | -0.02 | -0.26 |
<!-- end:queue_reactive -->

![Queue-reactive simulation vs data](docs/figures/real_queue_reactive.png)

This is a negative result. INTC and CSCO are the large-tick stocks the model is meant for, but even calibrated on the same day it produces 42% to 49% of the observed mid moves per hour. Splitting the refill distribution by role makes move signs strongly mean-reverting (AC(1) of −0.25 to −0.32) where the data shows weak reversion (−0.05 to −0.14). Each queue's dynamics evidently depend on more than its own size; the joint model II of Huang et al. (2015) is the natural next step.

### Hawkes kernels: one exponential vs a mixture

<!-- begin:hawkes -->
| Symbol | Events | KS, one exponential | KS, 6 exponentials | Branching, one exp. | Branching, 6 exp. | AIC improvement |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| AAPL | 25,436 | 0.099 | 0.048 | 0.66 | 0.88 | 13,638 |
| MSFT | 35,337 | 0.155 | 0.101 | 0.65 | 0.88 | 23,280 |
| INTC | 23,767 | 0.144 | 0.085 | 0.66 | 0.87 | 16,198 |
| CSCO | 14,792 | 0.132 | 0.081 | 0.68 | 0.89 | 11,538 |
<!-- end:hawkes -->

![Fitted kernel norms over time scales and time-rescaling QQ](docs/figures/real_hawkes_kernels.png)

With one decay the fit settles on a time scale of 0.17 to 0.29 ms and puts the branching ratio at 0.65 to 0.68. Six decays from 0.1/s to 10,000/s pick up excitation at both millisecond and second scales, raise the branching ratio to 0.87 to 0.89 (close to the critical regime reported by Hardiman, Bercot & Bouchaud 2013), improve AIC by 11,538 to 23,280 and roughly halve the KS statistic. KS still rejects at these sample sizes, so neither model is the true one.

### Market making on the held-out day

<!-- begin:market_making -->
| Symbol, policy | P&L | Fills | Shares | P&L / 100 sh | Spread capture | Inventory | Rebates | 1 s markout (c/sh) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AAPL, symmetric | −$2,238 | 5,227 | 344,697 | −$0.65 | $894 | −$3,816 | $689 | -0.68 |
| AAPL, GLFT | −$3,239 | 8,426 | 560,511 | −$0.58 | $1,144 | −$5,503 | $1,121 | -0.69 |
| AAPL, micro-price | −$3,388 | 8,652 | 580,031 | −$0.58 | $1,206 | −$5,753 | $1,160 | -0.72 |
| AAPL, micro-price, pull threatened side | −$2,909 | 6,669 | 452,668 | −$0.64 | $744 | −$4,551 | $905 | -0.76 |
| MSFT, symmetric | −$872 | 1,702 | 140,328 | −$0.62 | $317 | −$1,468 | $281 | -0.39 |
| MSFT, GLFT | −$1,890 | 9,144 | 735,000 | −$0.26 | $1,433 | −$4,792 | $1,470 | -0.45 |
| MSFT, micro-price | −$1,265 | 7,386 | 603,333 | −$0.21 | $1,146 | −$3,616 | $1,207 | -0.45 |
| MSFT, micro-price, pull threatened side | −$289 | 4,276 | 357,299 | −$0.08 | $483 | −$1,483 | $715 | -0.48 |
| INTC, symmetric | −$132 | 52 | 4,334 | −$3.05 | $19 | −$157 | $9 | -0.70 |
| INTC, GLFT | −$515 | 2,832 | 197,414 | −$0.26 | $698 | −$1,607 | $395 | -0.39 |
| INTC, micro-price | −$790 | 1,645 | 120,887 | −$0.65 | $409 | −$1,434 | $242 | -0.42 |
| INTC, micro-price, pull threatened side | −$407 | 370 | 28,868 | −$1.41 | $86 | −$543 | $58 | -0.43 |
| CSCO, symmetric | −$249 | 50 | 4,700 | −$5.30 | $19 | −$271 | $9 | -0.35 |
| CSCO, GLFT | −$389 | 2,779 | 233,762 | −$0.17 | $805 | −$1,660 | $468 | -0.35 |
| CSCO, micro-price | −$220 | 2,200 | 188,325 | −$0.12 | $658 | −$1,253 | $377 | -0.35 |
| CSCO, micro-price, pull threatened side | −$71 | 1,503 | 131,701 | −$0.05 | $447 | −$773 | $263 | -0.35 |
<!-- end:market_making -->

![P&L by policy and markouts](docs/figures/real_market_making.png)

Calibration ($\sigma$, $A$, $k$, the micro-price table and the threshold) uses 30 Jul only; the run is 30 Aug, 100-share lots, at most 10 lots of inventory, 100 µs latency, a 0.20 c/share rebate and a 0.30 c/share taker fee. **Every policy loses money on every stock.** Spread capture and rebates are positive, but inventory losses are larger, and 1 s markouts of −0.35 to −0.76 c/share show why: by the time a passive order fills, the price has already moved against it. Pulling the threatened side cuts the loss per 100 shares from $0.26 to $0.08 for MSFT and from $0.17 to $0.05 for CSCO relative to GLFT. An honest reading is that queue position, not the quoting formula, decides passive P&L at this latency, and a policy that sits at the back of a long queue is filled mostly when it should not be.

### Transient-impact execution

<!-- begin:transient -->
| Symbol | Order (sh) | Exp. decay time | Power-law exponent | TWAP, power-law world | Exp.-optimal, power-law world | Power-optimal, power-law world | Exp.-optimal, exp. world |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AAPL | 12,593 | 257 s | 0.34 | 3.90 | 4.17 | 3.86 | 2.13 |
| MSFT | 7,537 | 709 s | 0.22 | 4.64 | 5.22 | 4.58 | 3.39 |
| INTC | 8,649 | 1859 s | 0.16 | 5.54 | 6.47 | 5.47 | 4.89 |
| CSCO | 4,231 | 2132 s | 0.25 | 2.98 | 3.88 | 2.93 | 2.71 |
<!-- end:transient -->

![Propagator decay fits and optimal schedules](docs/figures/real_transient_execution.png)

Selling 5% of the half-hour's market-order volume over 30 minutes in 61 trades, costed with the propagator fitted on 30 Jul and fitted in turn by an exponential and a power-law decay. The decay fitted by an exponential is far too slow for a world whose impact decays like a power law, so the exponential-optimal schedule costs more than TWAP (by 0.3 to 0.9 bps), while the power-law-optimal schedule saves a little (0.04 to 0.07 bps). The kernel's shape matters more than the optimiser.

### Forecasting the next mid move

<!-- begin:forecast -->
| Model | AAPL log-loss gain | AAPL macro F1 | MSFT log-loss gain | MSFT macro F1 | INTC log-loss gain | INTC macro F1 | CSCO log-loss gain | CSCO macro F1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| class prior | — | 0.20 | — | 0.13 | — | 0.28 | — | 0.27 |
| logistic, L1 imbalance | -0.2% | 0.30 | +0.4% | 0.36 | +5.1% | 0.28 | +4.1% | 0.27 |
| logistic, all features | +0.0% | 0.30 | +3.5% | 0.42 | +8.1% | 0.31 | +9.7% | 0.36 |
| gradient boosting | -3.8% | 0.32 | -0.1% | 0.40 | -1.6% | 0.38 | -2.6% | 0.39 |
| MLP (64-64) | -34.1% | 0.34 | -52.4% | 0.37 | -117.8% | 0.38 | -157.5% | 0.40 |
| DeepLOB-style CNN-LSTM | +0.8% | 0.20 | +3.3% | 0.33 | +1.2% | 0.29 | +1.8% | 0.30 |
<!-- end:forecast -->

![Log-loss gain over the class prior by model and stock](docs/figures/real_forecast.png)

Log-loss gain is the reduction in out-of-sample log loss relative to predicting the training day's class shares; positive is better, and it rewards calibrated probabilities rather than lucky argmaxes. The best model on MSFT, INTC and CSCO is a regularised logistic regression on the hand-built features (+3.5% to +9.7%). On AAPL nothing does much: the logistic regression ties the prior and the DeepLOB-style network beats it by 0.8% while almost always predicting the same class (macro F1 0.20, the prior's). Elsewhere the network gains 1.2% to 3.3%, less than the logistic regression. Gradient boosting and the MLP are worse than the prior on every stock: they are confidently wrong on a day whose outcomes are distributed differently (for MSFT the training day's most common outcome, "flat", is the rarest on the test day, at 25%). Accuracy is uninformative for INTC and CSCO, where about 70% of 5 s windows have no mid change and the logistic models predict "flat" throughout; [`results/real/forecast.json`](results/real/forecast.json) has accuracy, macro F1 and log loss for every cell. One train day and one test day is a hard but narrow test: it says these gains survive a month, not that they are stable.

---

## Can it make money? A pre-registered strategy test

**No rule found here makes money in a way you could rely on.** A queue-aware passive market maker was tuned on one day, checked on a second, frozen in a commit, and then run once on five Nasdaq days it had never seen. Without an exchange rebate every rule loses on those five days. With Nasdaq's top rebate tier ($0.00305 a share, which only the largest liquidity providers reach) one rule ends ahead, INTC at 10 µs latency, by $323 over five days, with a t-statistic of 1.2 across days. That is not evidence of an edge, and at 100 µs latency every rule loses at every tier.

### The protocol

1. **Fit on 30 Jul 2019 only.** [`scripts/strategy_search.py fit`](scripts/strategy_search.py) runs 528 rule settings per stock and latency (4,224 runs) from 09:45 to 15:45 and picks the one with the best 10 s markout edge after fees, with at least 100 fills. Markout edge, not P&L, is the score, so the search cannot pick a rule that was lucky on the day's drift.
2. **Check on 30 Aug 2019.** A rule passes if its edge and P&L there are both positive at the top rebate tier. Four of eight passed.
3. **Freeze before testing.** The chosen rules and their validation numbers were committed in `d16b35d` before any test day was read. [`results/strategy/fit_grid.json.gz`](results/strategy/fit_grid.json.gz) holds the full search behind them.
4. **Test once.** The frozen rules ran once on 30 Oct 2019, 30 Dec 2019, 30 Jan 2020, 30 Jan 2019 and 27 Mar 2019, which are Nasdaq's other public sample days. Nothing was changed afterwards. `make data-strategy` downloads them and `make strategy` reruns all four stages.

### The strategy and its costs

[`queue_maker.cpp`](cpp/src/queue_maker.cpp) replays the real book and keeps virtual post-only orders in the real queues. An order joins at the back, behind every displayed share at its price, and keeps its place as the touch moves. Placements and cancels arrive after a fixed latency (10 µs or 100 µs), and an order can still fill while its cancel is in flight. The rules decide when to stand in the queue and when to leave it: join only when the near side holds a large enough share of the level-1 queue, leave when that share falls, skip queues that are too long, leave when nearly at the front with little behind, quote up to three levels, skew by inventory, and never hold more than 500 shares.

An order fills when the shares ahead of it have traded, when an aggressive order sweeps through its price, when a new order on the other side crosses it, or when a hidden execution prints strictly through its price. Every fill is charged at 2019 rates from [`costs.py`](python/tickforge/costs.py): the SEC Section 31 fee on sales at the rate in force that day, the FINRA trading activity fee, the $0.0030 taker fee on the end-of-day flatten, and each of four rebate tiers (none, $0.0015, $0.0020, $0.00305).

### Results on the five test days

<!-- begin:strategy -->
| Stock | Latency | Passed 30 Aug | Test P&L, no rebate | Test P&L, $0.0015 | Test P&L, $0.0020 | Test P&L, $0.00305 | Days > 0 (top) | Fills | Baseline P&L (top) |
|---|---:|:---:|---:|---:|---:|---:|---:|---:|---:|
| AAPL | 10 us | no | -859 | -797 | -776 | -732 | 1 of 5 | 560 | -5,618 |
| AAPL | 100 us | no | -834 | -644 | -580 | -447 | 3 of 5 | 1,623 | -11,426 |
| MSFT | 10 us | yes | -2,060 | -1,200 | -913 | -310 | 3 of 5 | 7,072 | -5,439 |
| MSFT | 100 us | no | -1,578 | -1,096 | -936 | -598 | 2 of 5 | 3,783 | -7,534 |
| INTC | 10 us | yes | -621 | -157 | -2 | 323 | 3 of 5 | 3,560 | -728 |
| INTC | 100 us | no | -2,621 | -1,551 | -1,195 | -446 | 2 of 5 | 8,622 | -1,392 |
| CSCO | 10 us | yes | -864 | -442 | -302 | -7 | 3 of 5 | 3,303 | 285 |
| CSCO | 100 us | yes | -637 | -500 | -455 | -359 | 1 of 5 | 1,013 | -80 |
<!-- end:strategy -->

![Daily P&L of each frozen rule on the five test days](docs/figures/real_strategy.png)

P&L is in dollars over all five days, trading 100-share lots, after every fee and the end-of-day flatten. "Baseline" always quotes one lot at both touches with no rules. [`results/strategy/report.md`](results/strategy/report.md) and [`summary.json`](results/strategy/summary.json) are written by [`scripts/strategy_report.py`](scripts/strategy_report.py) from [`test.json`](results/strategy/test.json).

- **The rules lose less than the baseline mostly by trading less.** They trade 3 to 33 times fewer shares. Per share, before rebates, they do better than the baseline only for MSFT and INTC at 10 µs and AAPL at 100 µs. On CSCO the untuned baseline does better than either rule, and ends $285 ahead at the top tier on 1.4 million shares, which is the rebate and little else.
- **Validation helped, but not enough.** The four rules that passed on 30 Aug did better on the test days than the four that failed, but three of them still lost at the top tier, and all four lost without a rebate.
- **The only positive number depends on the rebate.** INTC at 10 µs earns 10 s markout edge on all five days at the top tier, but loses $621 without a rebate. It needs about $0.0020 a share just to break even. CSCO at 10 µs is flat at the top tier.

### Why passive fills lose

- **Fills come when the queue is being eaten.** About 55% of test fills came from the queue draining through our order. A level that is being depleted is usually about to give way, so the price tends to move against the fill: after fees and before rebates, the frozen rules' 10 s markouts are −0.2 to −0.9 c/share on the test days.
- **Joining selectively does not fix it.** On the fit day, positive edge at the top tier was found in 0% of settings for AAPL, 4% to 17% for MSFT, 9% to 31% for INTC and 33% to 49% for CSCO, so the best of 528 settings is partly selected noise. That is what the test days show.
- **Taking liquidity is worse.** A logistic 5 s direction signal crossed the spread on both sides and lost 0.6 to 4 c/share after fees, and lost even before them. Resting orders deep in the book to catch sweeps filled rarely and had no edge.

### A correction made along the way

The first version also filled our order when a hidden execution printed at our own price. On the real days, the displayed queue at that price was still there after every such print (MSFT: 407 at the bid, 369 at the ask; CSCO: 191 and 144), so hidden orders traded first and ours would not have filled. Those fills had positive markouts and made the strategy look better than it was. Only prints strictly through our price now count, and a test pins this down.

### What this does not show

- **It is still optimistic.** Our orders never change the replayed flow, latency is a fixed number rather than a distribution, and a hidden print through our price is assumed to fill us (26% of test fills). Each of these flatters the result.
- **Five days, four stocks, one venue.** A real desk would test months, and route across venues with the consolidated quote. A rule that wins on five days could still lose on the next five.
- **Firm-level economics are missing.** The top rebate tier needs a very large share of all US volume, and co-location, data and clearing costs are not counted.

---

## Round 2: more days, more ideas, the same test

**None of the eight ideas makes money in a way you could rely on.** The two rules that survived tuning both end ahead on the 13 test days, the closing auction rule by $2,041 and the late-day reversal by $1,282, but each is up on fewer than half the days, each total comes from a single good day, and neither is close to significant (p = 0.23 and 0.24 against a bar of 0.0063).

The market-making rules above lost on unseen days, so round 2 widened the search: every stock instead of four, 21 trading days instead of 7, and five new ideas that take liquidity or trade the auctions. The protocol was the same, and it was written down before any fitting.

### The protocol

- **Data.** Nasdaq's public server also holds full TotalView-ITCH days from 2021, December 2025 and May to June 2026. The 8 days of 2019-20 are used to tune; the 13 later days (2021-07-13, 2021-08-13, 2025-12-08 to 12, 2025-12-16 to 18, 2026-05-15, 2026-05-18, 2026-06-12) are used once to test. The test days are years after the fit days, so the test also asks whether an edge outlived a change in the market.
- **One pass over every stock.** [`tf_scan`](cpp/tools/tf_scan.cpp) rebuilds every stock's book from each day's file and writes the auction imbalance messages with the book 1 ms and 100 ms after each, every opening and closing cross with the book just before it, and top-of-book and cumulative flow snapshots every second for about 200 names and every 100 ms for 15. [`tickforge.scan`](python/tickforge/scan.py) reads them.
- **Costs, with no rebate.** $0.0030 a share to take liquidity, $0.0016 a share in the closing cross and $0.0015 in the opening cross (Nasdaq's highest tiers), the SEC Section 31 fee at the rate in force on each day ($0 from 14 May 2025, $20.60 per million from 4 Apr 2026), and a FINRA trading activity fee set above any published rate.
- **Written down first.** [`docs/round2_plan.md`](docs/round2_plan.md) fixes the ideas, each grid, how a rule is chosen and the pass bar. It was committed before fitting; the changes made later are listed at its end with their reasons, and none was made after a test day was read.
- **Chosen on the fit days only.** A grid point qualifies if it trades on at least 6 of the 8 days, averages at least 20 trades a day and makes money on at least 6 days. The qualifying point with the highest median daily profit is frozen. The frozen rules were committed (`f420ec2`) before any test day was read.
- **Tested once.** A rule makes money only if its total test profit is positive, it is up on more than half the test days and a one-sided t-test of daily profit gives p below 0.05 / 8, because eight ideas have been tried in all (the three from round 1 and five here).

### The ideas

1. **Closing auction imbalance.** From 15:55 Nasdaq publishes, every second, the shares left unmatched in the closing cross and the price it would print at now. Buy at the ask when buyers are unmatched (sell at the bid when sellers are) and close in the cross. After 15:55 only imbalance-only orders can be added, which fill only if the imbalance is still on our side at the close; otherwise the position is closed after the cross at the bid minus a cent.
2. **Opening auction imbalance.** The same at 9:28 to 9:30, out in the opening cross.
3. **Index lead-lag.** When QQQ or SPY has moved over the last 0.5 to 5 s and a large stock has not, trade the stock 100 ms later and hold 1 s to 2 min.
4. **Intraday flow momentum or reversal.** Every minute, rank about 200 names by return, signed volume or order-flow imbalance over the last 1 to 30 minutes and trade the top and bottom names for 5 to 60 minutes.
5. **Late-day momentum or reversal, out in the close.** Gao, Han, Li and Zhou (2018) find that the market's last half hour tends to continue its earlier move. At 15:00 to 15:50, rank names by their return so far and trade the top and bottom 10 or 25, closing every position in the closing cross to pay the cross fee instead of a second spread. This idea was added before fitting, when the others looked likely to fail.

### Results on the 13 test days

<!-- begin:round2 -->
| Idea | Grid points | Qualify on fit days | Fit P&L of chosen rule | Test P&L | Test days > 0 | p (one-sided) | Makes money? |
|---|---:|---:|---:|---:|---:|---:|:---:|
| Closing auction imbalance | 1,620 | 4 | $1,638 | $2,041 | 6 of 13 | 0.232 | no |
| Opening auction imbalance | 810 | 0 | not tested | | | | no |
| Index lead-lag | 128 | 0 | not tested | | | | no |
| Intraday flow momentum or reversal | 288 | 0 | not tested | | | | no |
| Late-day momentum or reversal, out in the close | 48 | 1 | $115 | $1,282 | 4 of 13 | 0.239 | no |
<!-- end:round2 -->

![Daily P&L of the two frozen round 2 rules on the 13 test days](docs/figures/round2_test.png)

[`results/round2/report.md`](results/round2/report.md) is written by [`scripts/round2/report.py`](scripts/round2/report.py) from the `*_fit.json` and `*_test.json` files beside it; [`frozen.json`](results/round2/frozen.json) holds the two rules exactly as committed before the test, and `source_md5.json` the checksum of every day's file.

- **Both totals rest on one day.** The closing auction rule made $2,503 on 17 Dec 2025 and lost $461 over the other 12 days; its median day lost $25. The late-day rule made $1,531 on 18 May 2026 and lost $249 over the other 12; its median day lost $67. With the day-to-day spread seen here ($750 and $486), about 140 to 150 test days would be needed for these averages to clear the bar, if they are real at all.
- **The closing auction rule does what it was built to do.** It made 627 trades, about 48 a day, and 75% of them were closed in the cross by imbalance-only orders; the rest were closed after the cross at the bid minus a cent. On the fit days it made $1,638, $1,460 of it from trades closed in the cross. On the test days it averaged about $3 a trade, which is small next to the noise from one stock's last few minutes.
- **The opening auction is too thin.** The best opening settings were up on 7 or 8 of the 8 fit days, but found only 2 to 7 trades a day, so none qualified. 23% of the 810 settings made money on the fit days.
- **Crossing the spread loses.** Index lead-lag lost at all 128 settings (the best lost $2,324 over 8 days): by the time a stock lags QQQ or SPY by enough to see on Nasdaq's own book, paying the spread and $0.003 a share twice costs more than the catch-up. Intraday flow momentum and reversal lost at all 288 settings, by at least $23,000 over 8 days, because each round trip pays the spread plus $0.006 a share in fees, and the signals predict a smaller move than that.

### What round 2 does not show

- **One venue.** The signals and fills use Nasdaq's book only, not the consolidated quote, and imbalance-only fills assume our order is filled whenever the final imbalance is on our side and at least our size.
- **No feedback.** Our orders never change the replayed flow or the auction, which flatters every result.
- **A small, uneven test set.** 13 days spread over five years can hold one unusual day, and here each result does. A positive total on these days is a reason to collect more days, not a reason to trade.

---

## Round 3: daily data since 1926, 6,700 unseen days

**Still no rule clears the bar, but one comes close: my own crash-aware residual industry momentum earned 4.2% a year after costs on 2000 to 2026, with p = 0.026.** That would count as significant for a single idea, but it is the thirteenth idea tried across three rounds, and the pre-registered bar of 0.05 / 13 = 0.0038 is not met. The three published ideas tested did worse.

Round 2 showed the limit of single Nasdaq days: its best rule would have needed about 140 test days to judge, and Nasdaq publishes only three more full ITCH days. Round 3 therefore uses daily returns from Kenneth French's data library (the market, the risk-free rate, the momentum factor and 49 value-weighted industry portfolios built from all CRSP stocks, delisted firms included), so a rule can be tested on 27 unseen years instead of 13 unseen days. The plan, the code and its tests were committed before any data was downloaded ([`docs/round3_plan.md`](docs/round3_plan.md), commits `6339a0b` and `962a69b`), the chosen rules were frozen in `73087b3`, and the test was run once (`145b8af`).

### The protocol

- **Fit on 3 Nov 1926 to 31 Dec 1999, test once on 3 Jan 2000 to 30 Oct 2026** (about 19,500 and 6,700 trading days).
- **A grid point qualifies** if its Newey-West t-statistic on monthly net returns is at least 2 on the fit years and it makes money in more than half of them. The qualifying point with the highest fit Sharpe ratio is frozen.
- **Costs on every change of weight:** 10 bps of each dollar traded in industry baskets plus a 0.25% a year borrow fee on shorts; 2 bps for the market through index futures; and for the momentum factor, which turns over heavily, an assumed 0.5% a month per unit held plus 10 bps on each change in its scaling.
- **The bar:** a positive mean, money made in more than half the test years, and a one-sided p below 0.05 / 13, since 13 ideas have now been tried. The volatility-managed market is judged on what it earns beyond a beta to the market that was frozen with the rule.

### The ideas

9. **Industry momentum** (Moskowitz and Grinblatt 1999): buy the industries with the best past L months and short the worst. 36 settings.
10. **Industry short-term reversal:** buy last week's or last month's losing industries and short the winners. 8 settings.
11. **Risk-managed momentum** (Barroso and Santa-Clara 2015): hold the momentum factor scaled to a target volatility. 9 settings.
12. **Volatility-managed market** (Moreira and Muir 2017): hold more of the market when its recent variance is low and less when it is high. 8 settings.
13. **Crash-aware residual industry momentum (my own):** industry momentum crashes when the market rebounds after a fall, because the losing industries are then the high-beta ones (Daniel and Moskowitz 2016). This rule ranks industries on the part of their past return that the market does not explain, using each industry's beta over the year before, and sizes the whole book to 10% volatility a year from its own recent volatility. 8 settings.

### Results on 2000 to 2026

<!-- begin:round3 -->
| Idea | Grid points | Qualify on 1926-99 | Fit Sharpe | Test return a year | Test Sharpe | Test years up | p (one-sided) | Makes money? |
|---|---:|---:|---:|---:|---:|---:|---:|:---:|
| Industry momentum | 36 | 29 | 0.67 | 2.9% | 0.16 | 14 of 27 | 0.1918 | no |
| Industry short-term reversal | 8 | 0 | not tested | | | | | no |
| Risk-managed momentum | 9 | 9 | 0.37 | 0.4% | 0.03 | 14 of 27 | 0.4192 | no |
| Volatility-managed market (vs the market) | 8 | 5 | 0.29 | 0.8% | 0.13 | 15 of 27 | 0.2564 | no |
| Crash-aware residual industry momentum (mine) | 8 | 8 | 0.78 | 4.2% | 0.40 | 15 of 27 | 0.0257 | no |

Returns are net of every cost in the plan; for the volatility-managed market they are what it earns beyond the frozen beta times the market. The bar is a positive mean, more than half the test years up and p below 0.05 / 13 = 0.0038.

- Risk-managed momentum, 2012 on (after the paper's sample): -0.5% a year, Sharpe -0.05, p 0.600.
- Volatility-managed market (vs the market), 2016 on (after the paper's sample): 0.2% a year, Sharpe 0.04, p 0.457.
- Risk-managed momentum at 0.5 times the assumed cost: 2.9% a year, p 0.0564.
- Risk-managed momentum at 2 times the assumed cost: -4.8% a year, p 0.9965.
<!-- end:round3 -->

![Growth of $1 in each frozen round 3 rule on the test years](docs/figures/round3_test.png)

[`results/round3/report.md`](results/round3/report.md) is written by [`scripts/round3/r3report.py`](scripts/round3/r3report.py) from the `*_fit.json` and `*_test.json` files beside it; [`frozen.json`](results/round3/frozen.json) holds the rules exactly as committed before the test.

- **My residual momentum rule is the one lead.** It grew $1 to about $2.65 after costs, with 10.6% volatility a year and a worst fall of 26%. Its Sharpe ratio was 0.12 in 2000 to 2009, 0.70 in 2010 to 2019 and 0.37 from 2020, so most of the gain came in one decade. At its test Sharpe ratio it would need about 50 years of data to clear a bar that allows for 13 tries.
- **Plain industry momentum faded.** Its fit Sharpe ratio of 0.67 fell to 0.16, and it lost 42% in 2009, the momentum crash in the market rebound that residual ranking was meant to avoid. Residual ranking lost 11% that year.
- **Risk-managed momentum earned almost nothing after costs,** and lost money after 2011, the end of its paper's sample. Its verdict depends on the assumed cost: at half the cost it earns 2.9% a year (p = 0.056), at double it loses 4.8% a year.
- **The volatility-managed market added 0.8% a year over its frozen market beta,** and almost nothing after 2015, the end of its paper's sample, which is in line with Cederburg et al. (2020).
- **Short-term reversal lost on the fit years at every setting,** because weekly or monthly turnover at 10 bps costs more than the reversal pays.

### What round 3 does not show

- **These are portfolios, not trades.** French's industry portfolios are value-weighted baskets of every stock in an industry, rebalanced daily by construction. Holding them means trading many stocks or using sector funds, which do not match the 49 industries exactly, and the 10 bps cost is a guess, not a measurement.
- **The momentum factor's cost is an assumption,** and the risk-managed momentum result turns on it.
- **The ideas are not independent of the test years.** The papers behind ideas 11 and 12 studied years that overlap the test; their results after each paper's sample are reported above and are worse. Idea 13 was designed with the 2009 momentum crash in mind, which is in the test years, so even its p = 0.026 overstates the evidence.

## The near miss outside the US: 21 country markets

Round 3's best rule, my residual momentum rule (idea 13), missed the bar only because 13 ideas had been tried. A market it had never seen is the cleanest second look, so it was run once, unchanged, on non-US data. The plan was committed before the rule touched that data ([`docs/intl_test_plan.md`](docs/intl_test_plan.md), commit `3132f1d`), the code and its tests next (`a0f0fb5`), and the run came after.

### What was tested

Kenneth French publishes no industry portfolios outside the US, so the rule ranks **country markets** instead: the monthly value-weighted US-dollar return of 21 developed markets from his international files, from 1975 (or a country's first month) to December 2025. Momentum across country indices is a known effect (Chan, Hameed and Tong 2000; Asness, Moskowitz and Pedersen 2013), and like industries, country indices are broad baskets that futures and funds can trade.

The country files are monthly, so three parts of the rule had to move from days to months, all fixed in the plan: each country's beta is taken over 36 months instead of 252 days, the 10% volatility target uses the book's past 12 months instead of 63 days, and the book holds the top and bottom 4 countries of 20 (10 of 49, scaled; 3 when only 14 or 15 countries are eligible). The 12-month formation that skips a month, monthly rebalancing and the round 3 costs (10 bps per dollar traded, 0.25% a year to borrow) are unchanged. Every month is unseen, because the rule was chosen on US data only. As a single pre-registered test, the bar is a one-sided p below 0.05, with money made in more than half the years.

### Result: it fails

| | Return a year | Volatility | Sharpe | p (one-sided) | Years up | Worst fall |
|---|---|---|---|---|---|---|
| Feb 1979 to Dec 2025, as planned | 2.3% | 12.1% | 0.19 | 0.11 | 24 of 47 | −51% |
| The same at double cost | 0.8% | | | 0.35 | | |
| 2000 to 2025 only (not part of the bar) | −0.5% | | −0.04 | 0.58 | 11 of 26 | |

![Growth of $1 in rule 13 on 21 country markets](docs/figures/intl_test.png)

[`results/intl/countries_test.json`](results/intl/countries_test.json) holds every monthly return and the summaries, written by [`scripts/round3/intl.py`](scripts/round3/intl.py).

- **All of the gain came before 2000.** $1 grew to about $3 by 2000 (Sharpe 0.58 in the 1980s and 0.37 in the 1990s) and was worth about $2.12 at the end of 2025. Over 2000 to 2025, the years in which the US version earned 4.2% a year, the country version lost 0.5% a year.
- **The two versions are related but not the same bet.** Their monthly returns over the shared years have a correlation of 0.38.
- **Rule 13 is dropped.** The plan said that if it failed here, nothing about it would be changed and run again, and nothing has been.

### What this test does not show

- **Countries are not industries.** A failure here does not prove that residual industry momentum fails outside the US; that needs non-US industry data, which this project cannot reach.
- **Monthly data changes the rule.** A 36-month beta and a 12-month volatility estimate react more slowly than the daily versions, which matters most in sharp rebounds like 2009.
- **The returns are unhedged US dollars,** so currency moves are part of every country's return.

## Round 4: Europe, Japan and Asia Pacific, 20 unseen years

After the country test, the main data this project could reach that no round had used was Kenneth French's daily factors for Europe, Japan and Asia Pacific ex Japan: the market, size, value, profitability, investment and momentum, from November 1990. The plan was committed first ([`docs/round4_plan.md`](docs/round4_plan.md), `989bf4a`), then the code and its tests (`8f13eae`), and only then was the data downloaded. The chosen rules were frozen in `1f4d6b6` and the test was run once (`88e8e08`).

### The protocol

- **Fit:** 1 Nov 1990 to 31 Dec 2006. **Test:** 1 Jan 2007 to 30 Oct 2026, 238 months, used once.
- Every idea trades the three regions at once with equal weight. North America's factors are read only as a signal for idea 18.
- The rule for each idea is chosen exactly as in round 3, and the bar now allows for 18 ideas: p below 0.05 / 18 = 0.0028.
- **Costs:** 2 bps per dollar traded for regional index futures. Factors are charged 10 bps per change in weight, plus an assumed cost of holding them: 0.15% a month for size, value, profitability and investment and 0.5% a month for momentum, as in round 3.

### The ideas

15. **Time-series momentum** (Moskowitz, Ooi and Pedersen 2012): each region's market, long or short by the sign of its past 3, 6 or 12 months, sized to 10% volatility. Judged on what it earns beyond its fit-year market beta.
16. **Factor momentum** (Gupta and Kelly 2019; Ehsani and Linnainmaa 2022): each of the 15 regional factors held by the sign of its past 1, 6 or 12 months, long-short or long-only, with the book sized to 10% volatility.
17. **State-gated momentum** (Cooper, Gutierrez and Hameed 2004; Barroso and Santa-Clara 2015): each region's momentum factor, held only when that region's market has risen over the past 12, 24 or 36 months, sized to 10% volatility.
18. **US-led factor timing (my own):** each factor abroad held long or short by the sign of the same North American factor over the past 5, 21 or 63 days, with a one-day lag so that no US return after a region's close is used (Rapach, Strauss and Zhou 2013 find that US returns lead other markets).

### Results on 2007 to 2026

<!-- begin:round4 -->
| Idea | Grid points | Qualify on 1990-2006 | Fit Sharpe | Test return a year | Test Sharpe | Test years up | p (one-sided) | Makes money? |
|---|---:|---:|---:|---:|---:|---:|---:|:---:|
| Time-series momentum on regional markets (vs the market) | 6 | 5 | 0.83 | 0.6% | 0.06 | 8 of 20 | 0.3963 | no |
| Factor momentum | 6 | 3 | 0.83 | 0.3% | 0.05 | 11 of 20 | 0.4140 | no |
| State-gated momentum | 6 | 3 | 0.70 | 3.5% | 0.46 | 13 of 20 | 0.0159 | no |
| US-led factor timing (mine) | 6 | 0 | not tested | | | | | no |

Returns are net of every cost in the plan; for time-series momentum they are what it earns beyond the frozen beta times the equal-weighted regional market. The bar is a positive mean, more than half the test years up and p below 0.05 / 18 = 0.0028.

- Time-series momentum on regional markets (vs the market), 2010 on (after the papers' samples): -0.1% a year, Sharpe -0.01, p 0.512.
- Factor momentum, 2019 on (after the papers' samples): -0.4% a year, Sharpe -0.08, p 0.581.
- Factor momentum at 0.5 times the assumed holding cost: 1.8% a year, p 0.0759.
- Factor momentum at 2 times the assumed holding cost: -2.8% a year, p 0.9893.
- State-gated momentum at 0.5 times the assumed holding cost: 6.3% a year, p 0.0002.
- State-gated momentum at 2 times the assumed holding cost: -2.1% a year, p 0.9189.
<!-- end:round4 -->

![Growth of $1 in each frozen round 4 rule on the test years](docs/figures/round4_test.png)

[`results/round4/report.md`](results/round4/report.md) is written by [`scripts/round3/r4report.py`](scripts/round3/r4report.py) from the `*_fit.json` and `*_test.json` files beside it; [`frozen.json`](results/round4/frozen.json) holds the rules exactly as committed before the test.

- **State-gated momentum came closest.** Holding momentum only after a three-year rise in the market grew $1 to about $1.89 after costs, with 7.7% volatility a year and a worst fall of 13%. Its Sharpe ratio was 0.81 in 2007 to 2009, 0.48 in the 2010s and 0.27 from 2020, so it has weakened.
- **Its verdict turns on the cost assumption.** At half the assumed cost of holding momentum it would have earned 6.3% a year (p = 0.0002), and at double it loses 2.1% a year. This data cannot say what momentum really costs to hold in these markets, and choosing the cost after seeing the result would break the test, so it does not pass.
- **Time-series momentum paid off in 2008 and not since.** Beyond its market beta it earned 0.6% a year, and −0.1% a year from 2010, after its paper's sample.
- **Factor momentum earned 0.3% a year,** and lost money from 2019, after the papers on it appeared.
- **My US-led timing lost money on the fit years at five of six settings,** because the weekly versions paid more in trading costs than the signal earned, so it was never tested.

### What round 4 does not show

- **The holding costs are assumptions.** They decide the verdict on state-gated momentum, and real costs for small caps in Asia Pacific are likely higher than assumed.
- **These are factor portfolios, not funds.** A single momentum fund for each region would track French's factor only loosely, and its fee and tracking error would replace the assumed cost.

## The closest rule on real funds

Round 4's verdict on state-gated momentum turned on a guess: what it costs to hold the momentum factor. Real fund prices already include the fund's fees and its own trading, so the frozen rule (G 36, N 63) was run once on two iShares funds instead of French's factor: **long IMTM** (international momentum, from 2015) and **short EFA** (developed markets outside North America), in equal dollars. The plan, the code and its tests were committed before any prices were downloaded ([`docs/fund_test_plan.md`](docs/fund_test_plan.md), `9d9a4cc`).

- **The rule:** hold the spread only when EFA has risen over the past 36 months, sized to 10% volatility from the past 63 days and capped at 2 times, rebalanced at each month end and held from the next day.
- **Costs beyond the funds' fees:** 5 bps of each dollar traded in each fund and 0.25% a year to borrow EFA.
- **Bar:** one test of one rule, so p below 0.05 with a positive mean and more than half the years up. It was also checked against round 4's 0.0028.

### Result: it fails

| Test months | Return a year | Volatility | Sharpe | Years up | Worst fall | p (one-sided) | Makes money? |
|---|---:|---:|---:|---:|---:|---:|:---:|
| May 2015 to Dec 2026 | 1.4% | 8.1% | 0.18 | 6 of 12 | −14% | 0.266 | no |

![Growth of $1 in state-gated momentum on real funds and on French's factors](docs/figures/fund_test.png)

- **Cost was not the problem.** Over the same 138 months, the fund version earned 2.1% a year and round 4's French-factor version, with its assumed 0.5% a month holding cost, earned 1.7%. The two move together only loosely (correlation 0.57), so the 0.4-point gap is a rough guide, not a measurement of cost.
- **The rule earned little after 2015 either way.** It lost 0.3% a year from 2015 to 2019. Nearly all its gain came in 2020 (+24%) and 2024 (+15%), and it lost 10% in 2026, ending with $1 worth about $1.14.
- **So state-gated momentum is dropped.** On French's factors it earned 5.7% a year in 2007 to 2014 and 1.7% from 2015, so its round 4 result came mostly from years that no fund covers.

### What the fund test does not show

- **It is not new out-of-sample evidence.** IMTM's years were already in round 4's test, so a pass would only have settled the cost.
- **The pair is not French's factor.** IMTM holds only winners, includes Canada and is rebalanced twice a year; EFA excludes Canada. Shorting EFA is not the same as holding French's losers.
- **The borrow and trading costs are assumptions,** though small next to the funds' own fees, which are measured.

[`results/fund/fund_test.json`](results/fund/fund_test.json) holds every number above and the monthly returns, written by [`scripts/round3/fund.py`](scripts/round3/fund.py).

## Round 5: India, fourteen ideas on Nifty futures

Round 5 moved to Indian exchanges. Retail investors in India can go short only through futures, so every rule trades Nifty 50 futures (and Nifty Bank futures for one idea), with the index standing in for the futures price. Simple "try it and see" rules sit beside rules from papers, and all of them count toward the bar. The plan was committed first ([`docs/round5_plan.md`](docs/round5_plan.md), `51698ac`), then the code and its tests (`65178c9`), and only then were prices downloaded. The rules were frozen in `05ae2bb` and the test was run once (`f40ef68`).

### The protocol

- **Fit:** 17 Sep 2007 to 31 Dec 2016. **Test:** 1 Jan 2017 to 16 Dec 2026, used once.
- **Pre-sample check:** a rule that can run on the Sensex alone also had to make money beyond the Sensex on 1997 to 2007 to qualify.
- **Costs at 2026 rates for every year:** 1.66 bps a buy and 6.46 bps a sell, mostly the 0.05% securities transaction tax on sales, plus stamp duty, NSE and SEBI fees, brokerage, GST and 1 bp of slippage. A round trip costs about 8 bps.
- **Carry:** a long futures position pays 5% a year (the cash rate less the dividend yield) for each calendar day held over a close, and a short earns it.
- **Judged beyond the market:** each rule's return minus its fit-year beta times Nifty futures, so earning the market's own return does not count.
- **Bar:** 33 tests in all, so p below 0.05 / 33 = 0.0015, a positive mean and more than half the test years up.

### Results on 2017 to 2026

<!-- begin:round5 -->
| Idea | Grid points | Qualify on 2007-2016 | Fit Sharpe | Test return a year | Test Sharpe | Test years up | p (one-sided) | Makes money? |
|---|---:|---:|---:|---:|---:|---:|---:|:---:|
| 19. One weekday only | 10 | 0 | not tested | | | | | no |
| 20. Overnight or intraday | 4 | 0 | not tested | | | | | no |
| 21. Turn of the month | 6 | 6 | 0.85 | 0.7% | 0.12 | 6 of 10 | 0.379 | no |
| 22. Monthly expiry | 6 | 0 | not tested | | | | | no |
| 23. Before holidays | 4 | 0 | not tested | | | | | no |
| 24. Halloween | 2 | 0 | not tested | | | | | no |
| 25. Time-series momentum | 4 | 0 | not tested | | | | | no |
| 26. Moving average | 6 | 0 | not tested | | | | | no |
| 27. Buying after a big fall (mine) | 6 | 1 | 0.74 | −1.0% | -0.10 | 5 of 10 | 0.627 | no |
| 28. Bank Nifty against Nifty (mine) | 6 | 1 | 0.66 | −1.5% | -0.13 | 6 of 10 | 0.698 | no |
| 29. Volatility-managed | 2 | 0 | not tested | | | | | no |
| 30. Following the US | 4 | 0 | not tested | | | | | no |
| 31. Opening gaps (mine) | 4 | 0 | not tested | | | | | no |
| 32. High India VIX | 4 | 0 | not tested | | | | | no |

Returns are net of every cost in the plan and are what each rule earns beyond its frozen beta times Nifty futures. The bar is a positive mean, more than half the test years up and p below 0.05 / 33 = 0.0015.

- Turn of the month: in 2017 to 2021 −1.4%, from 2022 2.8%, at a 3% carry 0.9%, at a 7% carry 0.5%, at twice the costs −0.3%.
- Buying after a big fall (mine): in 2017 to 2021 −4.6%, from 2022 2.6%, at a 3% carry −0.8%, at a 7% carry −1.2%, at twice the costs −1.2%.
- Bank Nifty against Nifty (mine): in 2017 to 2021 −1.3%, from 2022 −1.7%, at a 3% carry −1.3%, at a 7% carry −1.7%, at twice the costs −4.1%.
<!-- end:round5 -->

![Growth of 1 in each frozen round 5 rule beyond the market on the test years](docs/figures/round5_test.png)

[`results/round5/report.md`](results/round5/report.md) is written by [`scripts/round3/r5report.py`](scripts/round3/r5report.py) from the `*_fit.json` and `*_test.json` files beside it.

- **The turn of the month was the best idea, and it faded.** All six versions earned 6% to 8.5% a year beyond the market on 2007 to 2016 and also made money on the Sensex from 1997 to 2007. Frozen as the last two days of a month and the first of the next, it earned 0.7% a year on the test years: −1.4% a year in 2017 to 2021 and 2.8% from 2022, with p = 0.38.
- **Buying at Monday's close and selling at Tuesday's lost money.** That is the Tuesday version of idea 19, and it lost 5.5% a year beyond the market on the fit years, so no weekday rule was tested.
- **Trading every day loses to costs.** Holding only overnight or only during the session means a round trip every day, about 20% a year in charges, mostly STT.
- **My two own rules failed.** Buying for five days after a fall of 2.5 standard deviations lost 1.0% a year, and 20-day momentum in Nifty Bank against Nifty lost 1.5% a year.

### What round 5 does not show

- **Yahoo's Nifty opens before late 2010 are mostly stale.** On more than half the days in 2008 to 2010 the recorded open sits within 0.05% of the previous close, before NSE's pre-open auction began in October 2010. The three ideas that trade at the open (20, 30 and 31) were judged partly on those years; none qualified.
- **Index, not futures.** The futures basis moves around the assumed 5% carry.
- **No single stocks.** Yahoo has no prices for delisted Indian stocks, so a stock-picking test would favour survivors.

## Round 6: Indian sectors and midcaps

Round 6 asked which part of the Indian market to hold, with the market's own move hedged away. Each rule holds cash baskets that track NSE sector or size indices and shorts Nifty futures for the same amount. The plan was committed first ([`docs/round6_plan.md`](docs/round6_plan.md), `919a52a`), then the code and its tests (`4f610f9`). Yahoo turned out to have no daily history for Nifty Media, so it was dropped before any return was computed (`d319e03`). The rules were frozen in `02dd512` and the test was run once (`9a6368c`).

### The protocol

- **Fit:** 5 Aug 2011 to 31 Dec 2018. **Test:** 1 Jan 2019 to 16 Dec 2026, used once.
- **Costs at 2026 rates:** about 17 bps a buy and 15 bps a sell for a cash basket (mostly the 0.1% STT on each side), 10 bps of slippage for Midcap 50, round 5's futures charges on the hedge, and a monthly futures roll of about 8 bps.
- **Timing:** a signal at day t's close is traded at the close of t + 1, because NSE's close is a 30-minute average.
- **Judged beyond the market,** as in round 5. **Bar:** 41 tests in all, so p below 0.05 / 41 = 0.0012, a positive mean and more than half the test years up.

### Results on 2019 to 2026

<!-- begin:round6 -->
| Idea | Grid points | Qualify on 2011-2018 | Fit Sharpe | Test return a year | Test Sharpe | Test years up | p (one-sided) | Makes money? |
|---|---:|---:|---:|---:|---:|---:|---:|:---:|
| 34. Sector momentum | 6 | 0 | not tested | | | | | no |
| 35. Sector reversal, weekly | 4 | 0 | not tested | | | | | no |
| 36. Low-volatility sectors | 4 | 1 | 0.74 | 3.8% | 0.47 | 4 of 8 | 0.044 | no |
| 37. Same-month seasonality | 2 | 0 | not tested | | | | | no |
| 38. Near the 52-week high | 2 | 0 | not tested | | | | | no |
| 39. Midcaps | 6 | 0 | not tested | | | | | no |
| 40. Weak rupee, long IT (mine) | 3 | 0 | not tested | | | | | no |
| 41. State against private banks (mine) | 4 | 0 | not tested | | | | | no |

Each rule is hedged with a short Nifty future. Returns are net of every cost in the plan and are what it earns beyond its frozen beta times Nifty futures. The bar is a positive mean, more than half the test years up and p below 0.05 / 41 = 0.00122.

- Low-volatility sectors: in 2019 to 2022 1.4%, from 2023 6.1%, at twice the costs 2.1%.
<!-- end:round6 -->

![Growth of 1 in the frozen round 6 rule beyond the market on the test years](docs/figures/round6_test.png)

[`results/round6/report.md`](results/round6/report.md) is written by [`scripts/round3/r6report.py`](scripts/round3/r6report.py) from the `*_fit.json` and `*_test.json` files beside it.

- **Low-volatility sectors came closest, and it is not enough.** Holding the two sectors with the calmest last 60 days (mostly FMCG and pharma) earned 7.2% a year beyond the market on 2011 to 2018 and 3.8% on 2019 to 2026. That p of 0.044 would look good alone, but not after 41 tests, and the rule made money in only 4 of the 8 test years. It earned 1.4% a year in 2019 to 2022 and 6.1% from 2023, and 2.1% at twice the costs.
- **Weekly switching loses to costs.** Holding last week's two worst sectors lost 24% a year on the fit years: a sector switch costs about 32 bps.
- **Midcaps were no edge.** Holding Nifty Midcap 50 against the Nifty lost 1.0% a year on 2011 to 2018 and 7.2% a year on 2007 to 2011.
- **My weak-rupee IT rule** earned 8.8% a year on the fit years at 60 days, but its t-statistic was 1.85 and it lost money on 2007 to 2011, so it was not tested.

### What round 6 does not show

- **Indices, not baskets.** Most sector ETFs started trading after 2019, and a real basket tracks its index with some error.
- **Price indices.** The hedge assumes the basket and the Nifty pay the same dividend yield; FMCG usually pays more than the Nifty, which would have helped the low-volatility rule slightly.
- **Short history.** Most sectors start in 2011, so the fit has about 7 years.

## Round 7: selling Nifty options

Round 7 stopped trying to predict direction and tested the best-known way Indian traders earn: selling Nifty options and collecting the premium buyers pay for protection. It used NSE's own daily option prices (the F&O bhavcopy files, 429 entry days, none missing). The plan was committed first ([`docs/round7_plan.md`](docs/round7_plan.md), `c3eaaa4`), then the code and its tests (`7b84704`). The rules were frozen in `3241dc0` and the test was run once (`a215061`).

### The protocol

- **Fit:** monthly expiries from January 2009 to December 2016. **Test:** January 2017 to November 2026, used once.
- **Trades:** monthly options sold at an entry day's close and held to expiry, settled against the Nifty close on expiry day. Returns are per rupee of Nifty notional.
- **Costs at 2026 rates:** 0.15% STT on premium sold and on bought options that expire in the money, NSE and SEBI fees, Rs 20 an order with GST, and slippage of 1% of the premium (at least Rs 0.50) on every leg. The hedge pays round 5's futures charges and carry.
- **Judged beyond the market,** as in rounds 5 and 6, over each holding period. **Bar:** 47 tests in all, so p below 0.05 / 47 = 0.00106, a positive mean and more than half the test years up.

### Results on 2017 to 2026

<!-- begin:round7 -->
| Idea | Grid points | Qualify on 2009-2016 | Fit Sharpe | Test return a year | Test Sharpe | Test years up | p (one-sided) | Makes money? |
|---|---:|---:|---:|---:|---:|---:|---:|:---:|
| 42. Short straddle | 2 | 0 | not tested | | | | | no |
| 43. Short strangle | 4 | 0 | not tested | | | | | no |
| 44. Iron condor | 2 | 0 | not tested | | | | | no |
| 45. Put writing | 2 | 1 | 0.90 | 0.4% | 0.07 | 6 of 10 | 0.378 | no |
| 46. Straddle when insurance is dear (mine) | 2 | 0 | not tested | | | | | no |
| 47. Delta-hedged straddle | 2 | 1 | 0.85 | 2.9% | 0.73 | 7 of 10 | 0.012 | no |

Returns are per rupee of Nifty notional, one per monthly expiry, net of every cost in the plan, and are what each rule earns beyond its frozen beta times Nifty futures. The bar is a positive mean, more than half the test years up and p below 0.05 / 47 = 0.00106.

- Put writing: in 2017 to 2021 −0.6%, from 2022 1.3%, at twice the costs 0.3%.
- Delta-hedged straddle: in 2017 to 2021 4.4%, from 2022 1.3%, at twice the costs 1.2%.
<!-- end:round7 -->

![Growth of 1 in each frozen round 7 rule beyond the market on the test expiries](docs/figures/round7_test.png)

[`results/round7/report.md`](results/round7/report.md) is written by [`scripts/round3/r7report.py`](scripts/round3/r7report.py) from the `*_fit.json` and `*_test.json` files beside it.

- **The delta-hedged straddle came closest of any rule in seven rounds.** Selling the at-the-money straddle after each expiry and hedging its direction every day with Nifty futures earned 3.8% a year of notional on 2009 to 2016 and 2.9% a year on the test expiries, with 7 of 10 years up. Its p of 0.012 does not clear a bar of 0.00106, and it earned 4.4% a year in 2017 to 2021 but 1.3% from 2022, and 1.2% at twice the costs. Its worst month lost 4.3% of notional (September 2019, the day of the corporate tax cut).
- **Selling options without a hedge did not pay.** The plain straddle lost 0.7% a year beyond the market on the fit years; the iron condor lost 2.6% a year, because four legs pay four sets of charges.
- **Put writing 5% below the market** qualified on 2009 to 2016 at 3.4% a year beyond the market, then earned 0.4% a year on the test expiries, and lost 13% of notional in March 2020.

### What round 7 does not show

- **Closing prices are not fills.** The 1% slippage and the doubled-cost check are the only guard; at twice the costs the hedged straddle keeps 1.2% a year.
- **Returns per rupee of notional, not of margin.** A straddle needs roughly 10% to 15% of notional as margin, so 2.9% of notional is very roughly 20% to 30% a year on margin, with losses scaled the same way.
- **No weekly options.** Only monthly contracts were tested.

---

## Round 8: picking Indian stocks

Round 8 left index products and picked individual shares: the 200 most traded NSE stocks each month, bought in an equal-weight basket of 20 or 40 against a short in Nifty futures of the same value. It used NSE's own daily share and delivery files for every trading day from October 2007 (4,712 days of each, none missing). The plan was committed first ([`docs/round8_plan.md`](docs/round8_plan.md), `caf5e86`), then the code and its tests (`ed37a1d`). The rules were frozen in `301cdfa` and the test was run once (`8a93d36`). That run had a mistake in the hedge, described below; the corrected rules were frozen in `da5004a` and tested in `3e04fce`.

### The protocol

- **Universe at each month end:** shares in the EQ series (no ETFs), at least 230 closes in the last 250 trading days, ranked by median traded value over 120 days, top 200.
- **Six ideas:** 12- or 6-month momentum skipping the latest month, low volatility over 60 or 250 days, the share of traded volume taken for delivery (mine), last month's losers, nearness to the 52-week high, and the cheapest or dearest share prices (mine).
- **Timing:** the signal uses the month-end close, the basket is bought at the next day's close and earns from the day after. Weights drift between monthly rebalances; the hedge is reset at each.
- **Costs at 2026 rates:** 0.1% STT on each side, 0.015% stamp duty on buys, NSE and SEBI fees with GST, and 0.10% slippage each way on shares, plus round 5's futures charges and the monthly roll.
- **Fit:** 2009 to 2016. **Test:** January 2017 to 16 December 2026, used once. **Bar:** 53 tests in all, so p below 0.05 / 53 = 0.00094, a positive mean and more than half the test years up, judged beyond the market.
- **Four amendments before the fit**, each committed before any rule was run: pre-2010 files have no ISIN, so stocks are followed by symbol; ETFs are excluded; NSE's previous close is not adjusted for splits and bonuses, so 398 events were taken from Yahoo Finance; and a share's new ISIN after a face-value change is joined to the old one. After them, moves beyond 40% fell to 0.0069% of the stock-days a rule could hold, inside the plan's 0.01% limit.

### Results on 2017 to 2026

<!-- begin:round8 -->
| Idea | Grid points | Qualify on 2009-2016 | Fit Sharpe | Test return a year | Test Sharpe | Test years up | p (one-sided) | Makes money? |
|---|---:|---:|---:|---:|---:|---:|---:|:---:|
| 48. Momentum | 4 | 0 | not tested | | | | | no |
| 49. Low volatility | 4 | 1 | 0.70 | 1.7% | 0.24 | 5 of 10 | 0.162 | no |
| 50. Delivery share (mine) | 4 | 0 | not tested | | | | | no |
| 51. Last month's losers | 2 | 0 | not tested | | | | | no |
| 52. Near the 52-week high | 2 | 0 | not tested | | | | | no |
| 53. Cheap or dear shares (mine) | 4 | 0 | not tested | | | | | no |

Returns are monthly, on capital, net of every cost in the plan, and are what each rule's basket earns beyond its frozen beta times Nifty futures, after its own Nifty futures short. The bar is a positive mean, more than half the test years up and p below 0.05 / 53 = 0.00094.

- Low volatility: in 2017 to 2021 2.9%, from 2022 0.4%, at twice the costs −0.0%; about 20 stocks held and 174.8% of capital traded a year.
<!-- end:round8 -->

![Growth of 1 in each frozen round 8 rule beyond the market on the test months](docs/figures/round8_test.png)

[`results/round8/report.md`](results/round8/report.md) is written by [`scripts/round3/r8report.py`](scripts/round3/r8report.py) from the `*_fit.json` and `*_test.json` files beside it.

- **The first run showed a pass, and it was a mistake.** The code charged the hedge with Nifty futures' excess return (spot less 5% a year of carry) while the shares were bought with cash, so a basket that only tracked Nifty earned about 5% a year from nothing. With that error low volatility showed 5.8% a year beyond the market with p = 0.00006. A check of the raw return found it; round 6 hedged against spot Nifty and was not affected. The as-run files are kept in [`results/round8/as_run_with_carry_error/`](results/round8/as_run_with_carry_error/), the plan records the correction, and a new test fails on the old code.
- **Corrected, nothing passes.** Only 250-day low volatility with 20 stocks qualified on 2009 to 2016 (5.4% a year, t = 2.1). On the test months it earned 1.7% a year beyond the market (p = 0.16), made money in 5 of 10 years, and earned nothing at twice the costs. Its raw hedged return was −1.3% a year: low-volatility stocks lagged Nifty, and the result beyond the market comes from their low beta.
- **Momentum, delivery share and last month's losers lost money on the fit years.** Buying the losers lost 14% a year beyond the market on 2009 to 2016; short-term reversal in liquid Indian large caps does not survive 0.4% round-trip costs.
- **The test years have been seen once.** The corrected rerun changes no grid, rule or bar and makes every rule worse by about the same amount, but it is not a clean out-of-sample test.

### What round 8 does not show

- **No dividends** in the share returns, which understates every long basket, low-volatility stocks most.
- **About ten real one-day moves beyond 40% are zeroed** (Satyam in January 2009, Yes Bank in March 2020 and a few others), as are demergers; a merger such as HDFC into HDFC Bank books the plan's 30% delisting loss.
- **Closing prices are not fills**, and the universe is the 200 most traded stocks only.

---

## Round 9: the hedged straddle on Bank Nifty and weekly options

Round 9 took the closest rule so far, round 7's delta-hedged straddle, and ran it unchanged on option series it had never seen. There was no fit and no grid: every setting is round 7's frozen rule, so the only choices were which series to test, and they were written down before any of their prices were read. It used NSE's daily F&O files for every trading day from May 2016 (2,620 days, one missing). The plan was committed first ([`docs/round9_plan.md`](docs/round9_plan.md), `72e7f28`), then the code and its tests (`76cf1dd`), a second amendment before the test (`0e45bad`) and the data check (`12dae66`). The test was run once (`31a41d3`).

### The protocol

- **The rule:** sell the at-the-money call and put at the close of the first trading day after the previous expiry, hold to expiry, and hold index futures against the straddle's delta, reset at every close from Black-76 deltas at the entry's implied volatility. Settled against the index close on expiry day.
- **Four tests:** Bank Nifty's monthly options (expiries January 2017 to November 2026), Bank Nifty's weekly options (June 2016 to November 2024, when NSE stopped them), Nifty's weekly options (February 2019 to December 2026), and the average of the three in each month that has them.
- **Costs at 2026 rates:** round 7's option charges and slippage, Bank Nifty's own lot size for brokerage, and round 5's futures charges and carry on the hedge.
- **Judged as it stands,** with beta fixed at 0, because there is no fit to estimate one from; the beta on the test months is reported as a check. **Bar:** 57 tests in all, so p below 0.05 / 57 = 0.000877, a positive mean and more than half the calendar years up.
- **Two amendments before the test.** The first, before any download, replaced a zero-skill run with a check that the new code reproduces round 7, and counts a period as weekly only if it lasts 10 calendar days or less. The second follows round 7's rule for picking the monthly contract (the latest next-month contract listed on the entry day) and matches contracts re-dated for holidays within three days. With it, the code reproduces all 119 of round 7's monthly returns exactly except two, explained below. Under 1% of periods were skipped for a missing price.

### Results

<!-- begin:round9 -->
| Test | Months | Return a year | Sharpe | Years up | p (one-sided) | Worst month | At twice the costs | Makes money? |
|---|---|---:|---:|---:|---:|---:|---:|:---:|
| 54. Bank Nifty monthly | Jan 2017 to Nov 2026 | 2.9% | 0.54 | 7 of 10 | 0.0517 | −8.2% (Sep 2019) | 0.9% | no |
| 55. Bank Nifty weekly | Jun 2016 to Nov 2024 | 3.8% | 0.47 | 6 of 9 | 0.0643 | −10.4% (Mar 2020) | 0.1% | no |
| 56. Nifty weekly | Feb 2019 to Dec 2026 | 3.4% | 0.65 | 8 of 8 | 0.0033 | −6.4% (Mar 2020) | 0.4% | no |
| 57. All three together | Jun 2016 to Dec 2026 | 2.9% | 0.55 | 7 of 11 | 0.0204 | −6.3% (Mar 2020) | 0.1% | no |

Returns are per rupee of index notional, summed over the contracts that expire in each month, net of every cost in the plan, with beta fixed at 0 (no market hedge beyond the daily delta hedge). The bar is a positive mean, more than half the calendar years up and p below 0.05 / 57 = 0.000877.

- Bank Nifty monthly: Jan 2017 to Nov 2021 4.9%, after that 0.8%; beyond the market at its test beta of 0.06, 2.4% (p = 0.086); deepest fall −9.7%.
- Bank Nifty weekly: Jun 2016 to Aug 2020 1.3%, after that 6.4%; beyond the market at its test beta of 0.17, 2.3% (p = 0.161); deepest fall −13.2%.
- Nifty weekly: Feb 2019 to Dec 2022 2.9%, after that 4.0%; beyond the market at its test beta of 0.10, 2.7% (p = 0.015); deepest fall −8.2%.
- All three together: Jun 2016 to Aug 2021 3.2%, after that 2.7%; beyond the market at its test beta of 0.09, 2.3% (p = 0.047); deepest fall −9.2%.
<!-- end:round9 -->

![Growth of 1 per rupee of notional in each round 9 test](docs/figures/round9_test.png)

[`results/round9/report.md`](results/round9/report.md) is written by [`scripts/round3/r9report.py`](scripts/round3/r9report.py) from the `*_test.json` files beside it.

- **Nifty weekly came closest of any rule in nine rounds, and still fails.** It earned 3.4% a year of notional with a Sharpe of 0.65 and made money in all 8 calendar years, but its p of 0.0033 is about four times the bar. At twice the costs it kept 0.4% a year and made money in only 4 of 8 years, so most of what it earns is the size of its trading costs.
- **Bank Nifty did no better than Nifty.** Its monthly straddle earned 4.9% a year to late 2021 and 0.8% after; its weekly straddle earned 1.3% a year in its first four years and 6.4% a year after, until NSE stopped the contract.
- **Every version lost most in a crash.** The worst months were September 2019 (the corporate tax cut) and March 2020, when the weekly Bank Nifty straddle lost 10.4% of notional in a month.
- **A small error in round 7 came to light.** April 2025's monthly contract was listed for 30 April but NSE moved it to 24 April for a holiday; round 7 settled it at the 24 April close and so entered May's straddle on 25 April. Its April and May 2025 returns should be −2.1% and −0.9% of notional, not −1.9% and −0.8%. Round 7's result was very slightly flattered (its raw return falls from 2.58% to 2.56% a year), which changes no verdict; round 7's files are left as run.

### What round 9 does not show

- **Closing prices are not fills.** Weekly straddles trade four or five times as often as monthly ones, so the cost assumption matters more here, and the doubled-cost check takes away almost all of the return.
- **Returns per rupee of notional, not of margin.** A straddle needs roughly 10% to 15% of notional as margin; losses scale the same way.
- **One rule.** Round 9 tested whether round 7's rule carries over, not whether a better hedge or strike would work; tuning one now would use test years already seen.

---

## Round 10: what India's stock futures and options say about the shares

Round 10 asked whether India's derivatives market knows something about a stock before its share price moves. In the US, stocks whose calls are dear relative to their puts beat those whose puts are dear (Cremers and Weinbaum 2010), and stocks with a steep put skew do worse (Xing, Zhang and Zhao 2010). India has one of the world's busiest single-stock futures and options markets, and its trading desks follow two rules of their own: buy a "long build-up" (price and open interest rising together) and read a high put-call ratio as bullish. Round 10 tested all four, and one idea of mine, on round 9's daily F&O files, which had never been parsed for stocks. The plan was committed first ([`docs/round10_plan.md`](docs/round10_plan.md), `9048bd0`), then the code and its tests (`149a7d1`), one amendment before the fit (`d457a3d`), the data check (`97bb11a`) and the fit (`14b668e`). The test was run once (`da106d7`).

### The protocol

- **The book:** on each monthly expiry day, rank every stock with a future by the idea's signal, then at the next day's close buy the top N stock futures and sell the bottom N, equal rupees in each, and hold to the next expiry. Returns are per rupee of the long side. Trading futures makes the short side real: India allows no overnight short sale of shares, but a short future is ordinary.
- **Five ideas, 16 grid points:** the call-put volatility spread (N 10 or 20), the put skew (N), open-interest build-up over 5 or 20 days (N), the gap between next month's and this month's future (direction, N), and the put-call ratio (direction, N). Implied volatilities use Black-76 with the same-expiry future as the forward.
- **Costs at 2026 rates:** round 5's futures charges, and slippage of 0.05% each way on stock futures, five times Nifty's. Every position is bought and sold every month.
- **Corporate actions:** where a future's daily move differs from the share's split-adjusted move (round 8) by more than 5 points, the share's move is used. 345 such days were replaced.
- **Fit on July 2016 to December 2020 expiries** (54 months): a point qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. **Test once on January 2021 to November 2026** (71 months). **Bar:** 62 tests in all, so p below 0.05 / 62 = 0.000806, a positive mean and more than half the calendar years up, beyond the frozen beta times Nifty futures.
- **One amendment before the fit.** The first data check failed: 6.0% of held position-days had no share return to check against, above the 5% limit, because renamed stocks (TATAMOTORS, MCDOWELL-N, CADILAHC and others) were matched by their latest symbol. The fix matches each day's symbol to that day's share file, as round 8 does. After it, every position-day was matched.

### Results

<!-- begin:round10 -->
| Idea | Grid points | Qualify on 2016-2020 | Fit Sharpe | Test return a year | Test Sharpe | Test years up | p (one-sided) | Makes money? |
|---|---:|---:|---:|---:|---:|---:|---:|:---:|
| 58. Call-put volatility spread | 2 | 1 | 0.69 | −0.9% | −0.10 | 2 of 6 | 0.579 | no |
| 59. Put skew | 2 | 0 | not tested | | | | | no |
| 60. Open-interest build-up (desk rule) | 4 | 0 | not tested | | | | | no |
| 61. Futures calendar spread (mine) | 4 | 0 | not tested | | | | | no |
| 62. Put-call ratio (desk rule) | 4 | 0 | not tested | | | | | no |

Returns are one per monthly expiry, per rupee of the long side of a long-short book in stock futures, net of every cost in the plan, and are what each rule earns beyond its frozen beta times Nifty futures. The bar is a positive mean, more than half the test years up and p below 0.05 / 62 = 0.000806.

- Call-put volatility spread: in 2021 to 2023 1.4%, from 2024 −3.3%, at twice the costs −4.8%, long side against the market 3.4%, with no market adjustment −0.8%, short side against the market −4.2%.
<!-- end:round10 -->

![Growth of 1 per rupee of the long side for the tested round 10 rule](docs/figures/round10_test.png)

[`results/round10/report.md`](results/round10/report.md) is written by [`scripts/round3/r10report.py`](scripts/round3/r10report.py) from the JSON files beside it.

- **The US option signal did not carry over.** The call-put volatility spread earned 7.6% a year beyond the market on 2016 to 2020 with 4 of 5 years up, just enough to qualify. On 2021 to 2026 it lost 0.9% a year (p = 0.58) and made money in 2 of 6 years. Taken alone, its long side earned 3.4% a year against the market and its short side lost 4.2%.
- **The put skew had no edge** even on the fit years: 1.8% a year at N = 10 (t = 0.23) and −3.4% at N = 20.
- **The traders' long build-up rule lost heavily.** Buying the stocks whose price and open interest rose most over 5 days, and selling those whose price fell most as open interest rose, lost 22.5% a year on 2016 to 2020 and was down in all 5 years. On these years the move it chased reversed within the month.
- **The calendar spread and the put-call ratio lost in both directions,** by 2% to 6% a year, which is about what a monthly long-short book of stock futures pays in costs. Neither signal tells the good stocks from the bad.

### What round 10 does not show

- **Closing prices are not fills.** Stock futures beyond the largest names trade thinly, so 0.05% slippage each way may be too low.
- **Returns per rupee of the long side, not of margin.** A long-short book of stock futures needs margin on both sides, roughly 15% to 25% of each side's notional.
- **Black-76 is used undiscounted,** with calendar days to expiry; at one month this barely moves the implied volatilities.
- **One fit window of four and a half years.** The rules were tuned on 54 months, and a different window might have frozen a different point.

---

## Round 11: does the build-up rule work backwards?

Round 10's "long build-up" rule lost 22.5% a year on its fit years and was down in all five, which is as consistent as any rule in this repo, only the wrong way round. Round 11 asked whether it works backwards: whether stocks that traders pile into on a rise fall back over the next month, and those they pile into on a fall recover, as short-term reversal does in US stocks (Lehmann 1990; Jegadeesh 1990). Round 10 had run no rule of this kind on 2021 to 2026, so those years were unseen; its fit years were not, and the plan says so. The plan was committed first ([`docs/round11_plan.md`](docs/round11_plan.md), `66cd65b`), then the code and its tests (`b8b3adf`), one amendment (`43c10c3`), the data check (`8a1984a`) and the fit (`6de78e6`). The test was run once (`191a939`).

### The protocol

- **Everything as round 10:** the same stock futures, monthly periods, long-short book per rupee of the long side, costs, corporate-action rule, fit (July 2016 to December 2020 expiries) and test (January 2021 to November 2026).
- **Four ideas:** 63, the build-up rule turned around (buy the 10 stocks whose price fell most over 5 days while their futures open interest rose, sell the 10 that rose most), **frozen as written with no tuning**, its fit window used only for its beta; 64, a 5-day reversal over every stock (N 10 or 20); 65, the same reversal only where open interest fell (N); and 66, a random idea, the reversal of the expiry day's own move (N).
- **Bar:** 66 tests in all, so p below 0.05 / 66 = 0.000758, a positive mean and more than half the calendar years up, beyond the frozen beta times Nifty futures.
- **One amendment before the fit.** Idea 65 failed the data check: in 13% of fit periods fewer than 40 stocks had falling open interest, above the 10% limit. It was withdrawn before any return was computed, and still counts toward the 66 tests.

### Results

<!-- begin:round11 -->
| Idea | Grid points | Qualify on 2016-2020 | Fit Sharpe | Test return a year | Test Sharpe | Test years up | p (one-sided) | Makes money? |
|---|---:|---:|---:|---:|---:|---:|---:|:---:|
| 63. The build-up rule reversed (fixed) | 1 | fixed | 0.65 | −9.0% | −0.59 | 1 of 6 | 0.943 | no |
| 64. Five-day reversal | 2 | 0 | not tested | | | | | no |
| 65. Reversal where open interest fell (mine) | 2 | withdrawn before the fit | | | | | | no |
| 66. Expiry-day reversal (random) | 2 | 0 | not tested | | | | | no |

Returns are one per monthly expiry, per rupee of the long side of a long-short book in stock futures, net of every cost in the plan, and are what each rule earns beyond its frozen beta times Nifty futures. The bar is a positive mean, more than half the test years up and p below 0.05 / 66 = 0.000758.

- The build-up rule reversed (fixed): in 2021 to 2023 −3.5%, from 2024 −14.7%, at twice the costs −12.9%, long side against the market −4.6%, with no market adjustment −8.7%, short side against the market −4.1%.
<!-- end:round11 -->

![Growth of 1 per rupee of the long side for the reversed build-up rule](docs/figures/round11_test.png)

[`results/round11/report.md`](results/round11/report.md) is written by [`scripts/round3/r11report.py`](scripts/round3/r11report.py) from the JSON files beside it.

- **The reversal did not repeat.** Turned around, the build-up rule earned 15.0% a year on the fit years (t = 1.44, 4 of 5 years up), which only restates round 10's loss. On 2021 to 2026 it lost 9.0% a year beyond the market, with a deepest fall of 52%, and made money in 1 of 6 years. Both halves of the test lost, and so did both sides of the book. Round 10's loss on 2016 to 2020 was a feature of those years, not a pattern that held.
- **A plain 5-day reversal did not qualify:** 11.4% a year on the fit years at N = 10, but with a t of 0.81.
- **The expiry day's move did not reverse:** buying the expiry day's losers and selling its winners lost about 6% a year on the fit years at both sizes.

### What round 11 does not show

- **The fit years were not blind.** The reversed rule's fit result was known from round 10, and the 5-day reversal shares its price signal. The test years were unseen for all of them.
- **Monthly holding only.** A reversal may work over days rather than a month; a weekly book would pay about four times the costs, and this round did not test one.
- **Round 10's limits apply:** closing prices, not fills, and returns per rupee of the long side, not of margin.

---

## Round 12: selling option premium on Indian stocks

The only rules in this repo that came close sold Nifty option premium (rounds 7 and 9). Their weakness was size: one index and one position a month, so the p-value could not get small enough. Round 12 asked whether the same premium is there on single stocks, where a book can hold 20 to 50 positions a month. The US evidence is mixed: individual stock options carry a smaller premium than index options (Bakshi and Kapadia 2003; Driessen, Maenhout and Vilkov 2009), but their cross-section is mispriced, with options whose implied volatility sits far below the stock's recent realised volatility earning more (Goyal and Saretto 2009). The plan was committed first ([`docs/round12_plan.md`](docs/round12_plan.md), `70c2304`), then the code and its tests (`4342aeb`), the data check (`c112fb9`) and the fit (`6ab0bc3`).

### The protocol

- **The trade:** at the close of the day after each monthly expiry, sell (or buy) the call and put at the strike nearest the stock's future, hedge the straddle's delta at every close with the stock's future (round 7's rule), and close everything at the close of the day before the next expiry. Indian stock options and futures held to expiry are settled by delivery of the shares, which brokers do not let most clients take, so closing a day early is what traders do.
- **The stocks:** the 100 with the largest option open interest on the expiry day before entry. A stock with a split, bonus or special dividend adjustment in the period is not held; such adjustments are announced weeks ahead.
- **Three ideas, 6 grid points:** 67, sell straddles on the K stocks with the most open interest (K 20 or 50); 68, the volatility gap, buying straddles on the N stocks whose realised volatility is furthest above their implied volatility and selling them on the N furthest below (N 10 or 20); 69, my own, selling straddles on the K stocks with the highest implied volatility (K 10 or 20).
- **Costs at 2026 rates:** round 7's option charges, Rs 20 an order on Rs 10 lakh of notional, and **slippage of 2% of the premium each way**, twice round 7's for Nifty, because stock options trade far less; round 10's futures charges and slippage on every hedge trade.
- **Fit on July 2016 to December 2020 expiries**, test once on January 2021 to November 2026. **Bar:** 69 tests in all, so p below 0.05 / 69 = 0.000725.
- **The data check passed.** At entry, all 20 of the most-traded stocks had a traded at-the-money pair in the median period; at exit, 95% of legs had a traded close and under 2% had to be valued against the future.

### Results

<!-- begin:round12 -->
| Idea | Setting | Beyond the market a year | Before the market adjustment | Newey-West t | Years up | Qualifies? | Tested? |
|---|---|---:|---:|---:|---:|:---:|:---:|
| 67. Short hedged straddles | K = 20 | 1.4% | 2.6% | 0.32 | 2 of 5 | no | no |
| 67. Short hedged straddles | K = 50 | 2.0% | 3.1% | 0.57 | 3 of 5 | no | no |
| 68. Volatility gap | N = 10 | −11.5% | −11.1% | −3.36 | 0 of 5 | no | no |
| 68. Volatility gap | N = 20 | −13.5% | −13.4% | −8.09 | 0 of 5 | no | no |
| 69. Dearest options (mine) | K = 10 | 7.1% | 9.1% | 1.10 | 3 of 5 | no | no |
| 69. Dearest options (mine) | K = 20 | 5.5% | 7.3% | 1.14 | 3 of 5 | no | no |

Fit periods only (expiries July 2016 to December 2020), one return per monthly expiry, per rupee of notional on one side, net of every cost in the plan. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of its periods skipped. No setting qualified, so no rule was run on 2021 to 2026; the bar there would have been p below 0.05 / 69 = 0.000725.
<!-- end:round12 -->

[`results/round12/report.md`](results/round12/report.md) is written by [`scripts/round3/r12report.py`](scripts/round3/r12report.py) from the JSON files beside it.

- **The premium is there before costs, and costs take most of it.** Taking the fit years apart (a diagnostic only, not a test): selling straddles on 50 stocks earned 13.0% a year of notional before costs and 3.1% after. The highest-volatility 10 earned 24.1% before costs and 9.1% after, with a t of 1.10. Selling 50 straddles, the option legs' charges and slippage came to about 7% a year of notional, about half of it slippage, and the daily hedge's trading cost 3% more. A month's straddle premium is about 9% of the stock.
- **The US volatility-gap result points the right way in India, but costs drown it.** Before costs, buying the straddles with the largest gap and selling those with the smallest earned 4.8% a year on the fit years; after costs it lost 13.5%, with a t of −8. Buying straddles pays the same slippage as selling them and gives up the premium that sellers earn.
- **No rule was tested on 2021 to 2026,** so those years are still unseen for every option trade on single stocks.

### What round 12 does not show

- **Slippage is assumed, not measured.** NSE's daily files give closing prices but no bid and ask. The result turns on this number: at 1% each way, selling straddles on 50 stocks would have earned 4.9% a year on the fit years instead of 3.1%.
- **Daily hedging is one choice.** Hedging less often trades less; round 7 found Friday-only hedging did about as well on Nifty. This round did not test it.
- **Returns per rupee of notional, not of margin.** A short straddle on a stock needs roughly 20% to 30% of notional as margin.

---

## Round 13: the same straddles, traded less

Round 12 found that selling hedged straddles on Indian stocks earned 13% a year of notional before costs on 2016 to 2020 and about 3% after. Its daily hedge cost about 3% a year to trade, and round 7 had found that hedging Nifty only on Fridays did about as well as hedging daily. Round 13 asked whether hedging less often leaves enough to pass. The fit years are not blind here: the idea was chosen after seeing round 12's costs on them. The test years, 2021 to 2026, were still unseen. The plan was committed first ([`docs/round13_plan.md`](docs/round13_plan.md), `210729b`), then the code and its tests (`ccee8d8`, which also checks that round 12's fit results come out unchanged) and the fit (`ec16267`).

### The protocol

- **Round 12 exactly, except the hedge:** "weekly" sets the hedge at entry, re-sets it at the last close of each calendar week, and closes it at exit; "none" never hedges. Round 12's stocks, periods, data check and costs, including slippage of 2% of the premium each way, are unchanged.
- **Two ideas, 8 grid points:** 70, round 12's short straddles on the K stocks with the most open interest (K 20 or 50); 71, round 12's straddles on the K stocks with the highest implied volatility (K 10 or 20); each with a weekly hedge or none.
- **Fit on July 2016 to December 2020 expiries**, test once on January 2021 to November 2026. **Bar:** 71 tests in all, so p below 0.05 / 71 = 0.000704.

### Results

<!-- begin:round13 -->
| Idea | Setting | Beyond the market a year | Before the market adjustment | Newey-West t | Years up | Qualifies? | Tested? |
|---|---|---:|---:|---:|---:|:---:|:---:|
| 70. Short straddles, traded less | K = 20, weekly hedge | 0.4% | 1.8% | 0.11 | 3 of 5 | no | no |
| 70. Short straddles, traded less | K = 20, no hedge | −4.3% | −1.8% | −0.85 | 3 of 5 | no | no |
| 70. Short straddles, traded less | K = 50, weekly hedge | 1.8% | 3.0% | 0.52 | 4 of 5 | no | no |
| 70. Short straddles, traded less | K = 50, no hedge | −4.4% | −1.8% | −0.87 | 3 of 5 | no | no |
| 71. Dearest options, traded less | K = 10, weekly hedge | 1.0% | 3.1% | 0.15 | 3 of 5 | no | no |
| 71. Dearest options, traded less | K = 10, no hedge | −2.2% | 0.1% | −0.24 | 3 of 5 | no | no |
| 71. Dearest options, traded less | K = 20, weekly hedge | 1.8% | 3.9% | 0.39 | 3 of 5 | no | no |
| 71. Dearest options, traded less | K = 20, no hedge | −4.2% | −1.2% | −0.56 | 3 of 5 | no | no |

Fit periods only (expiries July 2016 to December 2020), one return per monthly expiry, per rupee of notional on one side, net of every cost in the plan (round 12's). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of its periods skipped. No setting qualified, so no rule was run on 2021 to 2026; the bar there would have been p below 0.05 / 71 = 0.000704.
<!-- end:round13 -->

[`results/round13/report.md`](results/round13/report.md) is written by [`scripts/round3/r13report.py`](scripts/round3/r13report.py) from the JSON files beside it.

- **Hedging less did not help.** On 50 stocks, the weekly hedge left 3.0% a year before the market adjustment, against 3.1% with the daily hedge, and no hedge lost 1.8%. On the 10 dearest options, the weekly hedge left 3.1% against round 12's 9.1%.
- **The weekly hedge saved costs but earned less.** Taking the fit years apart (a diagnostic only, not a test), on 50 stocks the hedge's trading cost fell from 3.0% to 1.6% a year of notional, but what the hedge itself earned before costs fell from 8.0% to 6.5%. On the 10 dearest, it fell from 11.8% to 4.6%. A delta hedge should earn about nothing on average, so this most likely means stock futures kept moving in the same direction within the month in those years, which a daily hedge follows more closely.
- **The cost that matters is the option legs'.** Without any hedge, the option legs on 50 stocks earned 5.0% a year before costs and lost 1.8% after them. Hedging less cannot reduce that.
- **No rule was tested on 2021 to 2026,** so those years are still unseen for option trades on single stocks.

### What round 13 does not show

- **Slippage is still assumed, not measured,** as in round 12. Everything here turns on the 2% of the premium each way.
- **Hedging in between was not tried.** Hedging only when the delta has moved by a set amount is another common choice; this round tested only weekly and none.

---

## Round 14: who holds Nifty futures

Rounds 12 and 13 found that single-stock options carry a premium their trading costs take. Round 14 went back to the cheapest trade in India, the Nifty future at about 8 bps a round trip (round 5), with a signal no earlier round used. Every evening NSE publishes how much index-futures open interest clients, proprietary desks, domestic institutions and foreign investors hold long and short. Indian traders watch the foreign investors' numbers closely, studies find that foreign flows move the Indian market (Chakrabarti 2001; Bose and Coondoo 2004), and in the US, individual investors' trades have been a contrarian signal (Kaniel, Saar and Titman 2008). The plan was committed first ([`docs/round14_plan.md`](docs/round14_plan.md), `080133a`), then the code and its tests (`3598688`), the data check (`dbf02fb`) and the fit (`673c70e`).

### The protocol

- **The trade:** round 5's Nifty future, costs and carry, rebalanced at each week's last close using the newest file dated before that day, so every signal is at least a day old when traded.
- **Three ideas, 12 grid points:** 72, follow the foreign investors: long when their net long share of index futures is above its median over the previous 60 or 250 files; 73, follow the change in their net contracts over the last 5 or 20 files; 74, my own, go against clients: short when their net long share is above its median over 60 or 250 files. Each either long or short, or long or flat.
- **Fit on 3 Jan 2012 (the first file) to 2018**, test once on 2019 to 2026. **Bar:** 74 tests in all, so p below 0.05 / 74 = 0.000676.
- **The data check passed.** The files cover 99.8% of Nifty trading days in the fit years and all of them in the test years.

### Results

<!-- begin:round14 -->
| Idea | Setting | Beyond the market a year | Newey-West t | Years up | Qualifies? | Tested? |
|---|---|---:|---:|---:|:---:|:---:|
| 72. Follow the foreign funds | median of 60 days, long or short | −0.5% | −0.11 | 3 of 7 | no | no |
| 72. Follow the foreign funds | median of 60 days, long or flat | −0.1% | −0.05 | 3 of 7 | no | no |
| 72. Follow the foreign funds | median of 250 days, long or short | −1.2% | −0.31 | 3 of 6 | no | no |
| 72. Follow the foreign funds | median of 250 days, long or flat | −0.5% | −0.28 | 3 of 6 | no | no |
| 73. Follow the foreign funds' change | change over 5 days, long or short | −9.1% | −1.72 | 3 of 7 | no | no |
| 73. Follow the foreign funds' change | change over 5 days, long or flat | −4.4% | −1.65 | 3 of 7 | no | no |
| 73. Follow the foreign funds' change | change over 20 days, long or short | −0.9% | −0.21 | 3 of 7 | no | no |
| 73. Follow the foreign funds' change | change over 20 days, long or flat | −0.5% | −0.21 | 3 of 7 | no | no |
| 74. Against the retail crowd (mine) | median of 60 days, long or short | −2.1% | −0.72 | 2 of 7 | no | no |
| 74. Against the retail crowd (mine) | median of 60 days, long or flat | −1.0% | −0.66 | 3 of 7 | no | no |
| 74. Against the retail crowd (mine) | median of 250 days, long or short | −3.5% | −1.13 | 1 of 6 | no | no |
| 74. Against the retail crowd (mine) | median of 250 days, long or flat | −1.7% | −1.09 | 1 of 6 | no | no |

Fit years only (3 Jan 2012 to 31 Dec 2018), Nifty futures rebalanced at each week's last close, net of round 5's costs and carry, monthly returns beyond the market. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so no rule was run on 2019 to 2026; the bar there would have been p below 0.05 / 74 = 0.000676.
<!-- end:round14 -->

[`results/round14/report.md`](results/round14/report.md) is written by [`scripts/round3/r14report.py`](scripts/round3/r14report.py) from the JSON files beside it.

- **Every setting lost money beyond the market on the fit years.** The best lost 0.1% a year. This is not a cost problem: before costs (a diagnostic only, not a test), the long-or-short settings earned between −7.1% and +0.4% a year.
- **Following the foreign investors' last week lost the most:** 9.1% a year after costs and 7.1% before them, with a t of −1.7. Turning it around would be a new idea fitted to years already seen, so it is not claimed here.
- **No rule was tested on 2019 to 2026,** so those years are still unseen for this signal.

### What round 14 does not show

- **Only index futures were used.** The files also give each group's index options and stock futures, which this round did not test.
- **Weekly rebalancing only.** A daily rule would trade more on a day-old signal; round 5 found that daily trading in Nifty futures costs about 20% a year.

---

## Round 15: three stock-futures signals from the shares' own past

Round 15 kept round 10's whole machine, its monthly long-short book of NSE stock futures, costs, fit and test, and gave it three signals built only from each share's daily returns: betting against beta (Frazzini and Pedersen 2014), lottery stocks (Bali, Cakici and Whitelaw 2011), and my own steady-winners score, after the "frog in the pan" finding that gains made of many small up days last longer (Da, Gurun and Warachka 2014). The plan was committed first ([`docs/round15_plan.md`](docs/round15_plan.md), `126d0dc`), then the code and its tests (`1b24fdb`), the data check (`7dd4200`) and the fit (`90cea88`).

### The protocol

- **Three ideas, 8 grid points:** 75, buy the N stocks with the lowest beta to the Nifty future over the last 60 or 120 days and sell the N with the highest; 76, buy the N with the smallest largest daily gain over the last 21 days and sell the N with the largest; 77, buy the N with the most up days less down days over the last 120 days and sell the N with the fewest. N is 10 or 20.
- **Fit on July 2016 to December 2020 expiries**, test once on January 2021 to November 2026. **Bar:** 77 tests in all, so p below 0.05 / 77 = 0.000649.
- **The data check passed.** Each idea had at least 40 scored stocks in at least 93% of fit periods.

### Results

<!-- begin:round15 -->
| Idea | Setting | Beyond the market a year | Newey-West t | Years up | Qualifies? | Tested? |
|---|---|---:|---:|---:|:---:|:---:|
| 75. Betting against beta | 60 days, N = 10 | 23.9% | 1.93 | 4 of 5 | no | no |
| 75. Betting against beta | 60 days, N = 20 | 13.9% | 1.60 | 4 of 5 | no | no |
| 75. Betting against beta | 120 days, N = 10 | 14.3% | 1.34 | 4 of 5 | no | no |
| 75. Betting against beta | 120 days, N = 20 | 11.0% | 0.97 | 4 of 5 | no | no |
| 76. Lottery stocks | N = 10 | 10.9% | 1.27 | 4 of 5 | no | no |
| 76. Lottery stocks | N = 20 | 6.9% | 1.44 | 3 of 5 | no | no |
| 77. Steady winners (mine) | N = 10 | 2.8% | 0.39 | 3 of 5 | no | no |
| 77. Steady winners (mine) | N = 20 | 3.2% | 0.56 | 3 of 5 | no | no |

Fit periods only (expiries July 2016 to December 2020), round 10's long-short book of stock futures, one return per monthly expiry, net of round 10's costs. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of its periods skipped. No setting qualified, so no rule was run on 2021 to 2026; the bar there would have been p below 0.05 / 77 = 0.000649.
<!-- end:round15 -->

[`results/round15/report.md`](results/round15/report.md) is written by [`scripts/round3/r15report.py`](scripts/round3/r15report.py) from the JSON files beside it.

- **Betting against beta came close to qualifying, and still missed.** With a 60-day beta and 10 stocks a side it earned 23.9% a year beyond the market on the fit years, up in 4 of 5 years, with a t of 1.93, just under the 2 needed to qualify. Before the market adjustment it earned 16.0% a year while the market earned 7.5%. The book sells high-beta stocks, so it moves against the market (a beta of −1.06), and the 23.9% counts what it earned after adding that market exposure back.
- **Lottery stocks pointed the right way but weakly:** 10.9% a year beyond the market with 10 stocks a side, t 1.27. Steady winners earned about 3% a year, t under 0.6.
- **No rule was tested on 2021 to 2026,** so those years are still unseen for all three signals.

### What round 15 does not show

- **The book is not beta-neutral.** Equal rupees long and short leave the book short the market when it sells high-beta stocks. Frazzini and Pedersen scale each side to a beta of one; this round did not.
- **Betting against beta's near miss is not a result.** A t of 1.93 on five years is what one of 77 tries can produce by chance, which is why the plan required 2 to qualify.

## Round 16: betting against beta, held at a beta of one

Round 15's best near miss was betting against beta, and its plan said why it was not a clean test: equal rupees long and short left the book short the market. Round 16 fixed that the way Frazzini and Pedersen (2014) do, scaling each side to a beta of one, and tested that one rule once. **I chose this round after seeing round 15's fit years,** so 2016 to 2020 are not blind here and are shown only as a description; 2021 to 2026 had not been run for any betting-against-beta book. The plan was committed first ([`docs/round16_plan.md`](docs/round16_plan.md), `d1cd82a`), then the code and its tests (`8e6d168`), the fit-year description and frozen market beta (`5dbaf7c`), and the test as run (`f84138f`).

### The protocol

- **One fixed rule, no grid (idea 78):** buy the 10 stock futures with the lowest 60-day beta to the Nifty future and sell the 10 with the highest, as in round 15. Each beta is shrunk to 0.6 × beta + 0.4, and each side is held at 1 / (its average shrunk beta) rupees per rupee of book, so each side should have a beta of about one. Costs are round 10's, times each side's size.
- **Test once on January 2021 to November 2026 expiries.** **Bar:** 78 tests in all, so p below 0.05 / 78 = 0.000641.

### Results

<!-- begin:round16 -->
| Years | Beyond the market a year | Newey-West t | p (one-sided) | Years up | Before the market adjustment |
|---|---:|---:|---:|---:|---:|
| 2016 to 2020 (seen before the rule was chosen) | −3.0% | −0.23 | 0.59 | 2 of 5 | 2.3% |
| **2021 to 2026 (the test)** | **−6.1%** | −0.54 | 0.70 | 2 of 6 | −3.6% |
| 2021 to 2023 | −8.3% | | 0.69 | 1 of 3 | |
| 2024 on | −3.9% | | 0.59 | 1 of 3 | |
| 2021 to 2026 at twice the costs | −11.3% | | 0.84 | 2 of 6 | |

One fixed rule: buy the 10 stock futures with the lowest 60-day beta to the Nifty future and sell the 10 with the highest, each side scaled to a shrunk beta of one, one return per monthly expiry, net of round 10's costs on each side's size. The market beta used for the test (0.71) was frozen on the fit years. Bar: p below 0.05 / 78 = 0.000641. Passes: no.
<!-- end:round16 -->

[`results/round16/report.md`](results/round16/report.md) is written by [`scripts/round3/r16report.py`](scripts/round3/r16report.py) from the JSON files beside it.

- **Held at a beta of one, betting against beta lost money.** On 2021 to 2026 it lost 6.1% a year beyond the market, up in 2 of 6 years, and it lost in both halves of the test. On the fit years, where the equal-rupee book of round 15 had earned 23.9%, this one lost 3.0% a year.
- **The scaling overshot.** The long side averaged about 2.0 rupees per rupee of book and the short side about 0.6, so the book was net long low-beta stocks. Its measured beta to the market was 0.71 on the fit years and 0.40 on the test years, not zero: the low-beta stocks moved with the market more in the month held than their past 60 days said.

### What round 16 does not show

- **This is not the last word on betting against beta in India.** The shrinkage and the 60-day window were fixed before the run and left as they were; changing them now would be another try chosen after seeing 2021 to 2026.
- **Round 15's equal-rupee book was never run on 2021 to 2026,** because it did not qualify on its fit years, and it stays untested.

## Round 17: the same calendar month, a year or more ago

A US stock's return in one calendar month tends to come back in the same month of later years (Heston and Sadka 2008), and the pattern shows up across countries and asset classes (Keloharju, Linnainmaa and Nyberg 2016). Round 6 tried it on Indian sector indices and nothing qualified; no round had tried it on single shares, so round 17 asked whether it holds in Indian shares, on round 8's machine: the 200 most traded NSE shares, the top N bought each month end against a short in Nifty, round 8's costs, fit on 2009 to 2016 and tested once from 2017. The plan was committed first ([`docs/round17_plan.md`](docs/round17_plan.md), `3a35faa`), then the code and its tests (`7ed9930`), the data check with one amendment (`ab78960`) and the fit (`93f077e`).

### The protocol

- **Two ideas, 6 grid points:** 79, buy the N shares with the best average return in the coming calendar month over the last 1 year, or the last 5 with at least 3 counted; 80, my own, the same-month average over 5 years less the average of the other 55 months. N is 20 or 40.
- **Bar:** 80 tests in all, so p below 0.05 / 80 = 0.000625 on the years from 2017.
- **Idea 80 failed the data check and was dropped before the fit,** still counted. It needs about four years of history and the share files start in October 2007, so it scored too few stocks in late 2010 and 2011. The plan's check window was set for idea 79; the amendment says so.

### Results

<!-- begin:round17 -->
| Idea | Setting | Beyond the market a year | Newey-West t | Years up | Qualifies? | Tested? |
|---|---|---:|---:|---:|:---:|:---:|
| 79. Same month (Heston and Sadka) | 1 year back, N = 20 | −8.4% | −1.67 | 1 of 8 | no | no |
| 79. Same month (Heston and Sadka) | 1 year back, N = 40 | −6.4% | −1.69 | 1 of 8 | no | no |
| 79. Same month (Heston and Sadka) | 5 years back, N = 20 | −7.8% | −1.60 | 2 of 7 | no | no |
| 79. Same month (Heston and Sadka) | 5 years back, N = 40 | −6.1% | −1.21 | 2 of 7 | no | no |
| 80. Same month less other months (mine) | dropped at the data check | | | | no | no |

Fit years only (2009 to 2016; settings that look 5 years back start in November 2010), round 8's book: the N chosen shares among the 200 most traded, bought in equal weights against a short in Nifty, net of round 8's costs. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so no rule was run from 2017; the bar there would have been p below 0.05 / 80 = 0.000625.
<!-- end:round17 -->

[`results/round17/report.md`](results/round17/report.md) is written by [`scripts/round3/r17report.py`](scripts/round3/r17report.py) from the JSON files beside it.

- **In Indian shares the same month did not come back; if anything it went the other way.** Every setting lost money beyond the market on 2009 to 2016, between 6.1% and 8.4% a year, with t between −1.2 and −1.7 and at most 2 years up.
- **Most of that loss is costs.** The book replaces almost all its holdings each month (about 10 times its capital a year each way). Before costs the settings lost between 1.0% and 3.0% a year, with t no further from zero than −0.6, so the shares' own calendar month said nothing about the coming month.

### What round 17 does not show

- **Losing on the fit years is not a reverse signal.** A t of −1.7 is what one of 80 tries can produce by chance, and turning the rule round now would be chosen after seeing 2009 to 2016.
- **Five years of history is short for this.** Heston and Sadka found the pattern up to twenty years back; the NSE files here start in 2007, so this round could look back at most five.

## Round 18: an unusual burst of trading

US shares traded unusually heavily over a day or a week tend to beat the market over the next month (Gervais, Kaniel and Mingelgrin 2001), which the authors read as attention drawing in new buyers. No earlier round ranked shares by a change in their own trading, so round 18 tried it on round 8's machine, with my own opposite case beside it: shares whose trading had dried up, which might be left cheap. The plan was committed first ([`docs/round18_plan.md`](docs/round18_plan.md), `36a7baf`), then the code and its tests (`5b119e4`), the data check (`17d2ea1`) and the fit (`5a37c45`).

### The protocol

- **Two ideas, 6 grid points:** 81, buy the N shares whose average rupees traded over the last 5 or 20 days rose most against the 120 days before; 82, my own, buy the N whose trading over the last 20 days fell most. N is 20 or 40.
- **Bar:** 82 tests in all, so p below 0.05 / 82 = 0.000610 on the years from 2017. **The data check passed:** every fit month end had all 200 shares scored.

### Results

<!-- begin:round18 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? | Tested? |
|---|---|---:|---:|---:|---:|:---:|:---:|
| 81. Volume shock | last 5 days, N = 20 | −7.5% | −2.3% | −1.66 | 2 of 8 | no | no |
| 81. Volume shock | last 5 days, N = 40 | −5.1% | −0.5% | −1.18 | 3 of 8 | no | no |
| 81. Volume shock | last 20 days, N = 20 | −5.5% | −0.7% | −0.90 | 3 of 8 | no | no |
| 81. Volume shock | last 20 days, N = 40 | −4.5% | −0.3% | −1.00 | 3 of 8 | no | no |
| 82. Shares nobody is trading (mine) | last 20 days, N = 20 | −16.7% | −12.5% | −2.69 | 2 of 8 | no | no |
| 82. Shares nobody is trading (mine) | last 20 days, N = 40 | −13.1% | −9.3% | −2.66 | 1 of 8 | no | no |

Fit years only (2009 to 2016), round 8's book: the N chosen shares among the 200 most traded, bought in equal weights against a short in Nifty, net of round 8's costs. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so no rule was run from 2017; the bar there would have been p below 0.05 / 82 = 0.000610.
<!-- end:round18 -->

[`results/round18/report.md`](results/round18/report.md) is written by [`scripts/round3/r18report.py`](scripts/round3/r18report.py) from the JSON files beside it.

- **A burst of trading told nothing about the next month.** Before costs the volume-shock baskets earned between −2.3% and −0.3% a year beyond the market, and after costs they lost 4.5% to 7.5%.
- **Shares nobody was trading did badly, the opposite of my guess.** They lost 13.1% to 16.7% a year beyond the market (t −2.7), up in at most 2 of 8 years, and 9.3% to 12.5% of that before costs.

### What round 18 does not show

- **The loss on neglected shares is not yet a rule.** It was found on 2009 to 2016, and it can be traded only by selling those shares, which round 8's long-only book cannot do. Testing it needs a fresh plan, a book that can sell (stock futures), and years it has not seen.

## Round 19: sell the shares nobody is trading, buy the ones everyone is

Round 18's neglected shares lost money on its fit years, but round 8's book could only buy them. **I chose this round after seeing that,** and moved the same volume ratio to round 10's book of stock futures, which buys the N highest and sells the N lowest each monthly expiry. Its fit years (July 2016 to December 2020 expiries) overlap round 18's only in the second half of 2016, and 2021 to 2026 had not been run for any volume score. The plan was committed first ([`docs/round19_plan.md`](docs/round19_plan.md), `f4d9a5c`), then the code and its tests (`bce7f8a`), the data check (`9e86447`) and the fit (`d12b527`).

### The protocol

- **One idea, 2 grid points (83):** each share's average rupees traded on NSE's cash market over 20 days against the 120 days before, matched to its stock future by symbol; buy the N highest and sell the N lowest, N = 10 or 20.
- **Bar:** 83 tests in all, so p below 0.05 / 83 = 0.000602. **The data check passed:** 91% of fit periods had at least 80 scored stocks; the first five lack the 140 days of history and are skipped.

### Results

<!-- begin:round19 -->
| Idea | Setting | Beyond the market a year | Newey-West t | Years up | Qualifies? | Tested? |
|---|---|---:|---:|---:|:---:|:---:|
| 83. Volume ratio, long the highest, short the lowest | 20 days against 120, N = 10 | 3.7% | 0.30 | 2 of 5 | no | no |
| 83. Volume ratio, long the highest, short the lowest | 20 days against 120, N = 20 | −5.0% | −0.67 | 2 of 5 | no | no |

Fit periods only (expiries July 2016 to December 2020), round 10's long-short book of stock futures, one return per monthly expiry, net of round 10's costs. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of its periods skipped. No setting qualified, so no rule was run on 2021 to 2026; the bar there would have been p below 0.05 / 83 = 0.000602.
<!-- end:round19 -->

[`results/round19/report.md`](results/round19/report.md) is written by [`scripts/round3/r19report.py`](scripts/round3/r19report.py) from the JSON files beside it.

- **Round 18's pattern did not carry over cleanly.** With 10 stocks a side the book earned 3.7% a year beyond the market (t 0.30), and with 20 it lost 5.0%.
- **The two sides went opposite ways.** Selling the neglected shares and holding the market earned 6.5% a year with 10 stocks and 3.9% with 20, after costs, so they did lag again. Buying the shares with a burst of trading lost 5.4% and 12.7% a year against the market, and that side sank the book.

### What round 19 does not show

- **The short side is not a result.** It was not a rule here, it was looked at after the fit, and its fit years are now seen; testing it alone would need its own plan and counts as another test.

## Round 20: sell the neglected stock futures, buy Nifty

Rounds 18 and 19 both found that shares whose trading had dried up went on to lag: round 18 on 2009 to 2016 shares, and round 19's short side on 2016 to 2020 stock futures. **I chose this round after seeing both,** so those years are not blind, and the fit years here are only described. 2021 to 2026 had not been run for any volume score. The plan was committed first ([`docs/round20_plan.md`](docs/round20_plan.md), `b2c1ae5`), then the code and its tests (`1821f68`), the fit-year description and frozen beta (`447cae5`) and the test as run (`3217fde`).

### The protocol

- **One fixed rule, no grid (84):** at each monthly expiry, sell equal amounts of the 20 stock futures whose shares' rupee trading over the last 20 days fell furthest against the 120 days before, and buy Nifty futures for the same total. 20 rather than round 19's better-looking 10, so the number of stocks was not picked on seen years.
- **Costs:** round 10's stock futures costs and round 5's Nifty futures costs, a buy and a sale each month.
- **Bar:** 84 tests in all, so p below 0.05 / 84 = 0.000595 on the test years.

### Results

<!-- begin:round20 -->
| Years | Beyond the market a year | Newey-West t | p (one-sided) | Years up | Before the market adjustment |
|---|---:|---:|---:|---:|---:|
| 2016 to 2020 (seen before the rule was chosen) | 5.6% | 0.73 | 0.24 | 2 of 5 | 2.6% |
| **2021 to 2026 (the test)** | **−1.1%** | −0.21 | 0.58 | 3 of 6 | −2.5% |
| 2021 to 2023 | 2.2% | | 0.33 | 2 of 3 | |
| 2024 on | −4.4% | | 0.70 | 1 of 3 | |
| 2021 to 2026 at twice the costs | −4.0% | | 0.79 | 1 of 6 | |

One fixed rule: at each monthly expiry, sell equal amounts of the 20 stock futures whose shares' rupee trading over the last 20 days fell furthest against the 120 days before, and buy Nifty futures for the same total, net of round 10's stock futures costs and round 5's Nifty futures costs. The market beta used for the test (−0.40) was frozen on the fit years, which were seen in rounds 18 and 19 before the rule was chosen. Bar: p below 0.05 / 84 = 0.000595. Passes: no.
<!-- end:round20 -->

[`results/round20/report.md`](results/round20/report.md) is written by [`scripts/round3/r20report.py`](scripts/round3/r20report.py) from the JSON files beside it.

- **It fails.** On 2021 to 2026 it lost 1.1% a year beyond the market (t −0.21, p = 0.58), up in 3 of 6 years. Before the market adjustment it lost 2.5% a year and was up in 1 of 6 years.
- **What held up did not last.** 2021 to 2023 made 2.2% a year beyond the market; 2024 on lost 4.4%. At twice the costs the whole test lost 4.0% a year.
- **The lag of neglected shares did not survive out of sample here.** On the fit years the rule made 5.6% a year beyond the market, much of it from adding back the market it leaned against (a beta of −0.40). On the test years the lean was smaller (−0.12), and the book lost money both with and without the market adjustment.

### What round 20 does not show

- **It does not rule out neglect as a signal on shares.** Round 18's large loss was on round 8's cash-market shares from 2009 to 2016; only stock futures, the larger and more traded names, were tested here.

## Round 21: the moon

A "random" rule of the kind the brief asked for, with a literature behind it: across 48 countries, stock returns were lower in the 15 days around a full moon than around a new moon, by 3% to 5% a year (Yuan, Zheng and Zhu 2006), and US returns were higher around new moons (Dichev and Janes 2003). No earlier round used the moon. The plan was committed first ([`docs/round21_plan.md`](docs/round21_plan.md), `11f5005`), with one amendment before any code (`66dd07f`: the mean moon is counted from Meeus's mean epoch, not the true new moon), then the code and its tests (`f2c44a9`) and the fit (`3c06abb`).

### The protocol

- **One idea, 4 grid points (85):** the moon's age at each day's close from the mean synodic month, which is within about 15 hours of the true moon. Hold Nifty futures long on days within k = 3 or 7 days of a new moon; in one mode, also short on days within k of a full moon. Round 5's machine, costs, carry and pre-sample check on the Sensex, 1997 to 2007.
- **Bar:** 85 tests in all, so p below 0.05 / 85 = 0.000588.

### Results

<!-- begin:round21 -->
| Idea | Setting | Beyond the market a year | Newey-West t | Years up | Sensex 1997 to 2007 | Qualifies? | Tested? |
|---|---|---:|---:|---:|---:|:---:|:---:|
| 85. The moon | within 3 days, long near new moons | 2.9% | 0.77 | 7 of 10 | 4.8% | no | no |
| 85. The moon | within 3 days, long near new moons, short near full moons | 4.6% | 0.86 | 6 of 10 | 6.0% | no | no |
| 85. The moon | within 7 days, long near new moons | 2.8% | 0.77 | 5 of 10 | 8.8% | no | no |
| 85. The moon | within 7 days, long near new moons, short near full moons | 5.7% | 0.91 | 5 of 10 | 17.3% | no | no |

Fit years only (17 Sep 2007 to 2016), round 5's Nifty futures book, close to close, net of round 5's costs and carry. The Sensex column is the pre-sample check, 1 Jul 1997 to 14 Sep 2007 on the Sensex alone. A setting qualifies with a Newey-West t of at least 2, more than half its fit years up and a positive pre-sample return. No setting qualified, so no rule was run on 2017 onwards; the bar there would have been p below 0.05 / 85 = 0.000588.
<!-- end:round21 -->

[`results/round21/report.md`](results/round21/report.md) is written by [`scripts/round3/r21report.py`](scripts/round3/r21report.py) from the JSON files beside it.

- **The sign is right everywhere, the size is not enough.** All four settings made money beyond the market on 2007 to 2016, 2.8% to 5.7% a year, and on the Sensex from 1997 to 2007, but no t reached 1, so nothing was tested from 2017.
- **The largest number is the pre-sample one.** Long near new moons and short near full moons, 7 days each way, made 17.3% a year beyond the Sensex on 1997 to 2007. That check only screens out rules; it does not pick one, and that number has been seen now.

### What round 21 does not show

- **It does not show the moon moves Indian prices.** Twenty years of mostly positive but small, noisy returns are what a weak effect and no effect both look like at this sample size.

## Round 22: the moon study's own rule, tested once

Round 21's moon rules all leaned the right way on 1997 to 2016 without qualifying. **I chose this round after seeing that,** and took the one rule that is Yuan, Zheng and Zhu's own design, the 15 days around each new moon against the 15 days around each full moon, as a single fixed test on 2017 to 2026, which no moon rule had touched. The plan was committed first ([`docs/round22_plan.md`](docs/round22_plan.md), `e34abe0`), then the code, its tests and the frozen rule (`03afc56`) and the test as run (`7eef386`).

### The protocol

- **One fixed rule, no grid (86):** long Nifty futures within 7 days of a new moon, short within 7 days of a full moon, on round 5's machine, with the beta round 21 estimated for it on 2007 to 2016.
- **Bar:** 86 tests in all, so p below 0.05 / 86 = 0.000581.

### Results

<!-- begin:round22 -->
| Years | Beyond the market a year | p (one-sided) | Years up |
|---|---:|---:|---:|
| Sensex, 1997 to 2007 (seen in round 21) | 17.3% | | |
| 2007 to 2016 (seen in round 21) | 5.7% | 0.18 | 5 of 10 |
| **2017 to 2026 (the test)** | **−3.6%** | 0.82 | 3 of 10 |
| 2017 to 2021 | −2.6% | 0.67 | 1 of 5 |
| 2022 on | −4.6% | 0.84 | 2 of 5 |
| 2017 to 2026 at twice the costs | −5.6% | 0.92 | 2 of 10 |

One fixed rule: long Nifty futures on days within 7 days of a new moon, short within 7 days of a full moon, close to close, net of round 5's costs and a carry of 5% a year. The market beta used for the test (0.04) was round 21's estimate on 2007 to 2016. Bar: p below 0.05 / 86 = 0.000581. Passes: no.
<!-- end:round22 -->

[`results/round22/report.md`](results/round22/report.md) is written by [`scripts/round3/r22report.py`](scripts/round3/r22report.py) from the JSON files it reads.

- **It fails, and points the wrong way.** On 2017 to 2026 it lost 3.6% a year beyond the market (p = 0.82), up in 3 of 10 years. Both halves lost money, 2.6% a year in 2017 to 2021 and 4.6% from 2022.
- **The earlier years now look like noise.** Twenty years of small gains, then ten years of small losses, is what a rule with no edge looks like.

## Round 23: momentum that came in small steps

Da, Gurun and Warachka (2014) found that US momentum comes almost entirely from winners whose gains arrived as many small daily moves, not a few big jumps. Round 8's plain momentum lost money on NSE shares from 2009 to 2016, so round 23 asked whether the steady winners alone did better. The plan was committed first ([`docs/round23_plan.md`](docs/round23_plan.md), `93557d4`), then the code and its tests (`65ea3dd`), the data check (`9f91b3a`) and the fit (`c890c23`).

### The protocol

- **One idea, 2 grid points (87):** among the 200 most traded shares, take the top half by return from 12 months back to the last month end; buy the N = 20 or 40 whose moves were most continuous (the share of down days less the share of up days, times the return's sign, lowest first), hedged with Nifty futures, on round 8's machine.
- **Bar:** 87 tests in all, so p below 0.05 / 87 = 0.000575. **The data check passed:** every fit month end had 100 scored shares.

### Results

<!-- begin:round23 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? | Tested? |
|---|---|---:|---:|---:|---:|:---:|:---:|
| 87. Frog in the pan | 12 to 1 months, top half, N = 20 | −4.2% | −1.2% | −1.10 | 4 of 8 | no | no |
| 87. Frog in the pan | 12 to 1 months, top half, N = 40 | −2.1% | 0.7% | −0.61 | 4 of 8 | no | no |

Fit years only (2009 to 2016), round 8's book: the N chosen shares among the 200 most traded, bought in equal weights against a short in Nifty, net of round 8's costs. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so no rule was run from 2017; the bar there would have been p below 0.05 / 87 = 0.000575.
<!-- end:round23 -->

[`results/round23/report.md`](results/round23/report.md) is written by [`scripts/round3/r23report.py`](scripts/round3/r23report.py) from the JSON files beside it.

- **Steady winners did no better than winners.** Both settings lost money beyond the market on 2009 to 2016, 4.2% and 2.1% a year, up in 4 of 8 years. Before costs they were about flat, so the costs of trading monthly took what little there was.

## Round 24: last month's winners, tested once

Round 8's last month's biggest losers lost 21.1% a year beyond the market on 2009 to 2016 with 20 shares (t −3.82, up in 1 of 8 years) and 14.3% with 40, so in India the losers kept losing. **I chose this round after seeing that,** and asked whether last month's biggest winners kept winning. 2017 onwards had not been run for any one-month return score. The plan was committed first ([`docs/round24_plan.md`](docs/round24_plan.md), `2eab03a`), with one amendment before any code (`5c848a7`: it had overstated how strong round 8's result was among all rounds), then the code and its tests (`c6ee0ef`), the fit-year description and frozen beta (`458b74c`) and the test as run (`71b9581`).

### The protocol

- **One fixed rule, no grid (88):** at each month end, buy the 40 of NSE's 200 most traded shares with the highest return over the month just ended, hedged with Nifty futures, on round 8's machine. 40 rather than 20, so the number was not picked by which of round 8's two numbers was larger.
- **Bar:** 88 tests in all, so p below 0.05 / 88 = 0.000568.

### Results

<!-- begin:round24 -->
| Years | Beyond the market a year | p (one-sided) | Years up |
|---|---:|---:|---:|
| 2009 to 2016 (seen before the rule was chosen) | −5.8% | 0.89 | 3 of 8 |
| **2017 to 2026 (the test)** | **−7.0%** | 0.93 | 4 of 10 |
| 2017 to 2021 | −15.2% | 0.99 | 1 of 5 |
| 2022 on | 1.1% | 0.43 | 3 of 5 |
| 2017 to 2026 at twice the costs | −12.1% | 0.99 | 3 of 10 |

One fixed rule: at each month end, buy the 40 of NSE's 200 most traded shares that rose most over the month just ended, in equal rupees, hedged with Nifty futures, net of round 8's costs. The market beta used for the test (0.34) was frozen on 2009 to 2016. Before the market adjustment the test years returned −4.4% a year. Bar: p below 0.05 / 88 = 0.000568. Passes: no.
<!-- end:round24 -->

[`results/round24/report.md`](results/round24/report.md) is written by [`scripts/round3/r24report.py`](scripts/round3/r24report.py) from the JSON files beside it.

- **It fails.** On 2017 to 2026 it lost 7.0% a year beyond the market (p = 0.93), up in 4 of 10 years. 2017 to 2021 lost 15.2% a year; 2022 on made 1.1%.
- **Both ends lagged.** Even on the fit years, the winners lost 5.8% a year beyond the market, so round 8's losing losers did not mean the winners won. Before costs the winners were about flat (−0.8% a year), and trading the whole book about ten times a year cost the rest.
- **A baseline for round 8's machine, which reframes rounds 8, 17, 18, 23 and 24.** Holding all 200 eligible shares in equal rupees against Nifty futures lost 5.7% a year beyond the market on 2009 to 2016 (4.3% before costs, t −1.52), and about nothing from 2017 (−0.6%). Every long-only pick on this machine started about 5% a year behind on its fit years. Against that baseline, last month's winners were about level on 2009 to 2016 and lagged by about 6% a year on 2017 to 2026, while round 8's losers lagged by 9% to 15% a year. This is a description (`python r24.py baseline`, [`results/round24/baseline.json`](results/round24/baseline.json)), not a test, and nothing was re-judged against it.

## Round 25: shares that lagged their usual companions

Chen, Chen, Chen and Li (2019) paired each US share with the shares whose returns had moved most like it, and found that a share which lagged those companions over a month tended to catch up the next month, beyond plain one-month reversal. Round 24 showed that buy-only books of NSE shares start behind the market, so round 25 used round 10's long-short book of stock futures, which buys and sells equal amounts. The plan was committed first ([`docs/round25_plan.md`](docs/round25_plan.md), `1c7b6f3`), then the code and its tests (`40493ab`), the data check (`7530501`) and the fit (`0c46e98`).

### The protocol

- **One idea, 2 grid points (89):** on each signal day, each stock future's share gets 20 companions, the other futures shares whose daily returns correlated most with its own over the 120 trading days before the last 20. The score is the companions' average return over the last 20 days less the share's own. Buy the N = 10 or 20 highest scores, sell the N lowest, on round 10's machine.
- **Bar:** 89 tests in all, so p below 0.05 / 89 = 0.000562. **The data check passed:** 49 of 54 fit periods had 80 or more scored stocks; the first 5 lacked 140 days of history and were skipped.

### Results

<!-- begin:round25 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Periods skipped | Qualifies? | Tested? |
|---|---|---:|---:|---:|---:|---:|:---:|:---:|
| 89. Lagged its companions | N = 10 | −4.4% | −0.9% | −0.61 | 2 of 5 | 5 of 54 | no | no |
| 89. Lagged its companions | N = 20 | −4.3% | −0.8% | −0.71 | 2 of 5 | 5 of 54 | no | no |

Fit years only (expiries July 2016 to December 2020), round 10's book: buy the N stock futures whose shares lagged their 20 most similar shares most over the last 20 trading days, sell the N that ran furthest ahead, in equal rupees, net of round 10's costs. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of periods skipped. No setting qualified, so no rule was run from 2021; the bar there would have been p below 0.05 / 89 = 0.000562.
<!-- end:round25 -->

[`results/round25/report.md`](results/round25/report.md) is written by [`scripts/round3/r25report.py`](scripts/round3/r25report.py) from the JSON files beside it.

- **Laggards did not catch up.** Both settings lost 4.3% to 4.4% a year beyond the market on 2016 to 2020 expiries (t −0.61 and −0.71), up in 2 of 5 years, so nothing was tested from 2021.
- **Before costs it was flat.** About −0.9% a year (`python r25.py gross`, [`results/round25/gross.json`](results/round25/gross.json), a description only), so the companion gap carried no signal on NSE stock futures and the monthly trading cost the rest.

## Round 26: rising delivery against falling delivery

NSE publishes, for each share and day, the part of the traded quantity taken for delivery rather than squared off the same day. Round 8 scored shares by how far their delivery share over the last 20 days had risen above its 250-day mean (idea 50, my own). On 2009 to 2016 the largest rises lost 6.7% to 8.0% a year beyond the market on round 8's buy-only machine and the largest falls lost 10.2% to 12.8%, so a book long the rises and short the falls would have gained about 4% to 5% a year. **I chose this round after seeing that,** and gave the score to round 10's long-short stock-futures book, which had never run it. The plan was committed first ([`docs/round26_plan.md`](docs/round26_plan.md), `1a72bd1`), then the code and its tests (`6e57c71`) and the data check, which failed (`07ab239`).

### The protocol

- **One idea, 2 grid points (90):** buy the N = 10 or 20 stock futures whose shares' delivery share rose most over the last 20 trading days against the last 250, sell the N where it fell most, on round 10's machine.
- **Bar:** 90 tests in all, so p below 0.05 / 90 = 0.000556.
- **Amendment 1, before the fit:** the first data check found no score in the first 11 fit periods, because the code counted the 250 days on round 10's calendar, which starts in 2016. The history was moved to round 8's calendar of share files from 2007 (`74bc2ac`, code `9f4dd08`), and the check run again passed: every fit period had 134 or more scored stocks (`5cc688d`). Only stock counts were looked at before the change. Then the fit (`2627d6f`).

### Results

<!-- begin:round26 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Periods skipped | Qualifies? | Tested? |
|---|---|---:|---:|---:|---:|---:|:---:|:---:|
| 90. Delivery share rose | N = 10 | 4.7% | 8.5% | 0.74 | 4 of 5 | 0 of 54 | no | no |
| 90. Delivery share rose | N = 20 | 9.5% | 13.4% | 1.90 | 4 of 5 | 0 of 54 | no | no |

Fit years only (expiries July 2016 to December 2020), round 10's book: buy the N stock futures whose shares' delivery share over the last 20 trading days rose most above its mean over the last 250, sell the N where it fell most, in equal rupees, net of round 10's costs. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of periods skipped. No setting qualified, so round 26 ran nothing from 2021; the bar there would have been p below 0.05 / 90 = 0.000556. Round 27 then tested N = 20 once.
<!-- end:round26 -->

[`results/round26/report.md`](results/round26/report.md) is written by [`scripts/round3/r26report.py`](scripts/round3/r26report.py) from the JSON files beside it.

- **The closest any round has come on the fit years, and still short.** At N = 20 the book earned 9.5% a year beyond the market on 2016 to 2020 expiries, up in 4 of 5 years, but its Newey-West t was 1.90 against the plan's 2. So round 26 tested nothing.

## Round 27: round 26's delivery rule, tested once

**I chose this round after seeing round 26's fit, and chose N = 20 because it was the better of its two settings.** No round had run the score on 2021 onwards. The plan was committed first ([`docs/round27_plan.md`](docs/round27_plan.md), `bafd5a6`), then the code, its tests and the frozen rule (`01e4f35`) and the test as run (`14c1f78`).

### The protocol

- **One fixed rule, no grid (91):** round 26's score, data and code at N = 20, with round 26's fit-year beta (0.01).
- **Bar:** 91 tests in all, so p below 0.05 / 91 = 0.000549.

### Results

<!-- begin:round27 -->
| Expiries | Beyond the market a year | p (one-sided) | Years up |
|---|---:|---:|---:|
| July 2016 to 2020 (seen before the rule was chosen) | 9.5% | 0.03 | 4 of 5 |
| **2021 to 2026 (the test)** | **−5.6%** | 0.96 | 1 of 6 |
| 2021 to 2023 | −2.7% | 0.80 | 1 of 3 |
| 2024 on | −8.7% | 0.94 | 0 of 3 |
| 2021 to 2026 at twice the costs | −9.5% | 1.00 | 0 of 6 |
| Bought side less the market | 0.8% | 0.42 | 3 of 6 |
| Sold side: the market less the shares sold | −6.4% | 0.92 | 1 of 6 |

One fixed rule: at each stock-futures expiry, buy the 20 stock futures whose shares' delivery share rose most over the last 20 trading days against the last 250, sell the 20 where it fell most, in equal rupees, net of round 10's costs. The market beta used for the test (0.01) was frozen on round 26's fit years. Before the market adjustment the test years returned −5.6% a year. Bar: p below 0.05 / 91 = 0.000549. Passes: no.
<!-- end:round27 -->

[`results/round27/report.md`](results/round27/report.md) is written by [`scripts/round3/r27report.py`](scripts/round3/r27report.py) from the JSON files beside it.

- **It fails, and turns around.** On 2021 to 2026 expiries it lost 5.6% a year beyond the market (p = 0.96), up in 1 of 6 years, and lost more from 2024 (8.7% a year). At twice the costs it lost 9.5%.
- **The sold side did the damage.** The futures bought did about as well as the market (0.8% a year better); the ones sold, where delivery had fallen, beat the market by 6.4% a year. A t of 1.9 on five years was not an edge.

## Round 28: shares that rise overnight

A share's move from one close to the next is its move overnight, from the close to the next open, plus its move during the day. Aboody, Even-Tov, Lehavy and Trueman (2018) read US shares' overnight moves as a gauge of how keen individual buyers are, since their orders fill at the open, and found that high overnight returns carried on in the short run. Individual buyers are a large share of Indian trading. Round 5 tested overnight holding for the Nifty as a whole; no round had scored single shares this way. The plan was committed first ([`docs/round28_plan.md`](docs/round28_plan.md), `d64c117`), then the code and its tests (`a654e24`), the data check (`36262dd`) and the fit (`28bf0c8`).

### The protocol

- **One idea, 4 grid points (92):** sum each share's daily overnight moves (log of the open over the previous close, from NSE's share files) over the last 20 days; buy the N = 10 or 20 stock futures with the highest sums and sell the lowest, or the reverse, on round 10's machine.
- **Bar:** 92 tests in all, so p below 0.05 / 92 = 0.000543. **The data check passed:** every fit period had 135 or more scored stocks.

### Results

<!-- begin:round28 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Periods skipped | Qualifies? | Tested? |
|---|---|---:|---:|---:|---:|---:|:---:|:---:|
| 92. Overnight moves | Buy overnight risers, N = 10 | −17.1% | −13.3% | −1.77 | 2 of 5 | 0 of 54 | no | no |
| 92. Overnight moves | Buy overnight risers, N = 20 | −12.9% | −9.1% | −1.93 | 1 of 5 | 0 of 54 | no | no |
| 92. Overnight moves | Buy overnight fallers, N = 10 | 9.4% | 13.3% | 0.97 | 3 of 5 | 0 of 54 | no | no |
| 92. Overnight moves | Buy overnight fallers, N = 20 | 5.2% | 9.1% | 0.78 | 3 of 5 | 0 of 54 | no | no |

Fit years only (expiries July 2016 to December 2020), round 10's book: each share's overnight moves (open over the previous close) summed over the last 20 share-file days; buy the N stock futures with the highest sums and sell the N lowest, or the reverse, in equal rupees, net of round 10's costs. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of periods skipped. No setting qualified, so no rule was run from 2021; the bar there would have been p below 0.05 / 92 = 0.000543.
<!-- end:round28 -->

[`results/round28/report.md`](results/round28/report.md) is written by [`scripts/round3/r28report.py`](scripts/round3/r28report.py) from the JSON files beside it.

- **In India the overnight keenness fades.** Buying the overnight risers lost 12.9% to 17.1% a year beyond the market on 2016 to 2020 expiries, the opposite of the US finding. The reverse book made 5.2% to 9.4% a year, but its t stayed under 1, so nothing was tested.
- **Before costs the fading side made 9% to 13% a year** (t about 1.4, `python r28.py gross`, a description only). Costs took about 4% a year.

## Round 29: how much of each stock future was rolled over

On expiry day, Indian traders who want to keep a futures position close the expiring contract and open the next one. Brokers' expiry notes quote each stock's rollover, the open interest in the later contracts as a share of all of it, against the stock's usual. Round 10 had tested open-interest desk rules and the futures calendar spread, but not the rollover itself. The plan was committed first ([`docs/round29_plan.md`](docs/round29_plan.md), `f596341`), then the code and its tests (`3f18af4`), the data check (`219ac68`), the fit and frozen rule (`5ee89cf`) and the test as run (`6ed07fb`).

### The protocol

- **One idea, 4 grid points (93):** each stock future's rollover on expiry day less its mean on the 3 expiry days before; buy the N = 10 or 20 highest and sell the lowest, or the reverse, on round 10's machine.
- **Bar:** 93 tests in all, so p below 0.05 / 93 = 0.000538. **The data check passed:** 52 of 54 fit periods had 80 or more scored stocks; the first 2 lacked 3 earlier expiries.

### Results

<!-- begin:round29 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Periods skipped | Qualifies? | Tested? |
|---|---|---:|---:|---:|---:|---:|:---:|:---:|
| 93. Rollover above its usual | Buy rolled over most, N = 10 | 10.1% | 13.8% | 3.07 | 4 of 5 | 2 of 54 | yes | yes |
| 93. Rollover above its usual | Buy rolled over most, N = 20 | −0.3% | 3.4% | −0.12 | 2 of 5 | 2 of 54 | no | no |
| 93. Rollover above its usual | Buy rolled over least, N = 10 | −17.5% | −13.8% | −5.14 | 1 of 5 | 2 of 54 | no | no |
| 93. Rollover above its usual | Buy rolled over least, N = 20 | −7.1% | −3.4% | −2.54 | 1 of 5 | 2 of 54 | no | no |

Fit years only (expiries July 2016 to December 2020), round 10's book: each stock future's rollover on expiry day (open interest in later contracts over all of it) less its mean on the 3 expiries before; buy the N highest and sell the N lowest, or the reverse, in equal rupees, net of round 10's costs. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of periods skipped; the qualifier with the highest Sharpe ratio was frozen and tested once.

The test of the frozen rule (buy rolled over most, N = 10, market beta 0.14 from the fit years):

| Expiries | Beyond the market a year | p (one-sided) | Years up |
|---|---:|---:|---:|
| **2021 to 2026 (the test)** | **−1.3%** | 0.59 | 2 of 6 |
| 2021 to 2023 | −4.0% | 0.69 | 1 of 3 |
| 2024 on | 1.5% | 0.43 | 1 of 3 |
| 2021 to 2026 at twice the costs | −5.1% | 0.82 | 2 of 6 |
| Bought side less the market | 0.8% | 0.42 | 4 of 6 |
| Sold side: the market less the futures sold | −1.6% | 0.62 | 2 of 6 |

Bar: p below 0.05 / 93 = 0.000538. Passes: no.
<!-- end:round29 -->

[`results/round29/report.md`](results/round29/report.md) is written by [`scripts/round3/r29report.py`](scripts/round3/r29report.py) from the JSON files beside it.

- **A clean fit that did not last.** Buying the 10 stock futures rolled over most above their usual and selling the 10 rolled over least earned 10.1% a year beyond the market on 2016 to 2020 expiries (t 3.07, up in 4 of 5 years), the strongest fit of any long-short round. On 2021 to 2026 it lost 1.3% a year (p = 0.59), up in 2 of 6 years.
- **The fit hung on the extremes.** With 20 stocks a side the same score was flat on the fit years (−0.3% a year), a sign that a few names carried the result.

## Round 30: shares that are hard to trade

Amihud (2002) measured how hard a share is to trade by how far its price moves per rupee traded, and found that US shares that were harder to trade earned more, as pay for that difficulty. Rounds 18 and 19 used the change in trading, not this level. The plan was committed first ([`docs/round30_plan.md`](docs/round30_plan.md), `21128d6`), then the code and its tests (`49e13f2`), the data check (`ca6441a`) and the fit (`bd950cc`).

### The protocol

- **One idea, 2 grid points (94):** each stock future's share, scored by the mean over the last 250 share-file days of the day's absolute return over the rupees traded; buy the N = 10 or 20 least liquid and sell the most liquid, the side the theory gives, on round 10's machine.
- **Bar:** 94 tests in all, so p below 0.05 / 94 = 0.000532. **The data check passed:** all 54 fit periods had 134 or more scored stocks.

### Results

<!-- begin:round30 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Periods skipped | Qualifies? | Tested? |
|---|---|---:|---:|---:|---:|---:|:---:|:---:|
| 94. Least liquid against most liquid | N = 10 | −21.7% | −17.8% | −2.65 | 0 of 5 | 0 of 54 | no | no |
| 94. Least liquid against most liquid | N = 20 | −15.2% | −11.3% | −2.06 | 1 of 5 | 0 of 54 | no | no |

Fit years only (expiries July 2016 to December 2020), round 10's book: buy the N stock futures whose shares moved most per rupee traded over the last 250 share-file days (Amihud's illiquidity) and sell the N that moved least, in equal rupees, net of round 10's costs. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of periods skipped. No setting qualified, so round 30 ran nothing from 2021; the bar there would have been p below 0.05 / 94 = 0.000532.
<!-- end:round30 -->

[`results/round30/report.md`](results/round30/report.md) is written by [`scripts/round3/r30report.py`](scripts/round3/r30report.py) from the JSON files beside it.

- **In Indian stock futures the hard-to-trade side lost.** Buying the 10 least liquid and selling the 10 most liquid lost 21.7% a year beyond the market on 2016 to 2020 expiries (t −2.65), down in all 5 years; with 20 a side it lost 15.2%. Nothing was tested.
- **Costs are not the reason.** Before costs the book still lost 11% to 18% a year. Among the large shares that have futures, the most traded ones did better, the opposite of the US finding.

## Round 31: shares near their 52-week high

George and Hwang (2004) found that US shares close to their 52-week high kept beating those far below it, because traders anchor to the high. The signal moves slowly, so the book trades little. It had been tried twice before on other books, on sector indices in round 6 (idea 38) and on buy-only share baskets in round 8 (idea 52); neither qualified. This round is the first on round 10's long-short stock futures, which can sell the shares far below their high. The plan was committed first ([`docs/round31_plan.md`](docs/round31_plan.md), `7f37d63`), then the code and its tests (`e540f63`), the data check and the fit.

### The protocol

- **One idea, 2 grid points (95):** each stock future's share, scored by its price on the signal day over its highest in the last 250 share-file days; buy the N = 10 or 20 nearest the high and sell the furthest below it, on round 10's machine.
- **Bar:** 95 tests in all, so p below 0.05 / 95 = 0.000526. **The data check passed:** all 54 fit periods had 134 or more scored stocks.

### Results

<!-- begin:round31 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Periods skipped | Qualifies? | Tested? |
|---|---|---:|---:|---:|---:|---:|:---:|:---:|
| 95. Near the 52-week high | N = 10 | 23.7% | 27.6% | 1.40 | 3 of 5 | 0 of 54 | no | no |
| 95. Near the 52-week high | N = 20 | 9.3% | 13.2% | 0.67 | 2 of 5 | 0 of 54 | no | no |

Fit years only (expiries July 2016 to December 2020), round 10's book: buy the N stock futures whose shares closed nearest their highest price of the last 250 share-file days and sell the N furthest below it, in equal rupees, net of round 10's costs. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of periods skipped. No setting qualified, so round 31 ran nothing from 2021; the bar there would have been p below 0.05 / 95 = 0.000526.
<!-- end:round31 -->

[`results/round31/report.md`](results/round31/report.md) is written by [`scripts/round3/r31report.py`](scripts/round3/r31report.py) from the JSON files beside it.

- **Large but too noisy.** With 10 a side the book earned 23.7% a year beyond the market on 2016 to 2020 expiries, but with a t of only 1.40 and 3 of 5 years up; with 20 a side, 9.3% (t 0.67). Nothing qualified, so nothing was tested.
- **It is a bet against the market.** The book's market beta was −0.86, because the shares furthest below their highs were the most volatile. The figures above remove that beta, but its swings are why the t stays low.

---

## Round 32: option volatility across expiries

Vasquez (2017) found that US delta-hedged straddles earn less when the near month's implied volatility is above the next month's (an inverted curve), often because the near month holds results that the market fears. Round 32 planned to sell round 12's hedged straddles on the stocks with the most inverted curve, selling only because round 12 showed that buying straddles loses most of the premium to costs. The plan was committed first ([`docs/round32_plan.md`](docs/round32_plan.md), `33cb34e`), then the code and its tests (`06774f2`) and the data check.

### The protocol

- **One idea, 2 grid points (96):** each stock's slope, the at-the-money implied volatility of the expiry after the period expiry less that of the period expiry, both from options traded on the signal day; sell delta-hedged straddles on the K = 10 or 20 with the lowest slope, on round 12's machine.
- **Bar:** 96 tests in all, so p below 0.05 / 96 = 0.000521.

### Results

<!-- begin:round32 -->
| Year | Stocks with a slope and a straddle, median a period | Fewest in a period |
|---|---:|---:|
| 2016 | 0 | 0 |
| 2017 | 0 | 0 |
| 2018 | 1 | 0 |
| 2019 | 2 | 0 |
| 2020 | 4 | 0 |
| 2021 | 14 | 3 |
| 2022 | 19 | 12 |
| 2023 | 20 | 14 |
| 2024 | 18 | 12 |
| 2025 | 22 | 14 |
| 2026 | 22 | 4 |

Of round 12's 100 stocks with the most option open interest, those whose options of both the period expiry and the next one traded at one strike (call and put) on the signal day, and which had a straddle at entry. The plan needed at least 40 in 90% of fit periods (July 2016 to December 2020 expiries); 100% of fit periods fell short, so the check failed and nothing was fitted or tested. Idea 96 still counts: the bar is now p below 0.05 / 96 = 0.000521.
<!-- end:round32 -->

[`results/round32/report.md`](results/round32/report.md) is written by [`scripts/round3/r32report.py`](scripts/round3/r32report.py) from the JSON file beside it.

- **The data cannot carry it.** Indian stock options of the second month barely traded before 2021: in the fit years a median of 0 to 5 stocks a period had a traded call and put at one strike in both months. Even in 2022 to 2026 it is about 20, too few for a book of 10 that needs 40 to rank. The plan's check failed, so nothing was fitted or tested.
- **Why not use settlement prices?** NSE sets the settlement price of an option that did not trade from a model, so a slope built from it would measure NSE's model, not traders' prices.

---

## Round 33: Nifty before Fed announcements

Lucca and Moench (2015) found that US shares rose about 0.5% on average in the 24 hours before scheduled Federal Reserve rate announcements from 1994 to 2011, and that other countries' indices rose with them. Nifty closes hours before the 14:00 New York announcement, so its move on the Indian day of an announcement falls inside that window. The plan was committed first ([`docs/round33_plan.md`](docs/round33_plan.md), `03ff95c`), then the code and its tests, the data check and the fit.

### The protocol

- **One idea, 2 grid points (97):** long the Nifty future over the last 1 or 2 Indian trading days up to each scheduled Fed announcement, on round 5's machine. Dates are the last days of scheduled meetings on the Fed's own pages (conference calls, notation votes and unscheduled meetings left out).
- **Bar:** 97 tests in all, so p below 0.05 / 97 = 0.000515. **The data check passed:** 8 scheduled announcements a year (7 in 2020, 9 in 2003), and every one in the fit and test years maps to an Indian trading day, 95% of them on the same date.

### Results

<!-- begin:round33 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Sensex 1997-2007 | Qualifies? | Tested? |
|---|---|---:|---:|---:|---:|---:|:---:|:---:|
| 97. Before the Fed | 1 day | 1.9% | 2.6% | 1.21 | 6 of 10 | 0.0% | no | no |
| 97. Before the Fed | 2 days | 0.7% | 1.3% | 0.40 | 5 of 10 | −0.1% | no | no |

Fit years only (17 Sep 2007 to 2016), round 5's machine: long the Nifty future over the last 1 or 2 Indian trading days up to each scheduled Fed announcement (75 in the fit years), flat otherwise, net of round 5's costs and carry, beyond the market. A setting qualifies with a Newey-West t of at least 2, more than half its years up and a positive mean on the Sensex from 1997 to 2007. No setting qualified, so round 33 ran nothing from 2017; the bar there would have been p below 0.05 / 97 = 0.000515.
<!-- end:round33 -->

[`results/round33/report.md`](results/round33/report.md) is written by [`scripts/round3/r33report.py`](scripts/round3/r33report.py) from the JSON files beside it.

- **Positive but small.** Holding only the announcement day earned 1.9% a year beyond the market on 2007 to 2016, about 0.26% a trade over 75 announcements, with a t of 1.21 and 6 of 10 years up. Holding two days earned less. Nothing qualified, so nothing was tested.
- **Not there in the earlier years.** On the Sensex from 1997 to 2007 the same rule earned nothing (0.0% a year), so the drift did not reach Indian shares in the years when Lucca and Moench found it strongest in the US.

---

## Round 34: Bank Nifty before RBI announcements

The same idea as round 33, at home: investors may be paid for holding risk into a scheduled decision of India's own central bank, and Bank Nifty is the index most tied to Indian rates. The RBI announces during Indian trading hours, so the window ends at the previous day's close. The plan was committed first ([`docs/round34_plan.md`](docs/round34_plan.md), `a4a77b8`), then the code and its tests, the data check and the fit.

### The protocol

- **One idea, 2 grid points (98):** long the Bank Nifty future over the last 1 or 2 Indian trading days before each RBI policy announcement, on round 5's machine. Dates come from the RBI's own yearly policy pages: entries titled as a policy statement or review, with minutes, schedules, background papers and reports left out, and entries under 8 days apart taken as one announcement.
- **Bar:** 98 tests in all, so p below 0.05 / 98 = 0.000510. **The data check passed:** 4 announcements a year to 2009-10, 6 to 8 since (off-cycle cuts such as 27 March 2020 included), and every one placed on an Indian trading day.

### Results

<!-- begin:round34 -->
| Idea | Setting | Beyond Bank Nifty a year | Before costs | Newey-West t | Years up | Qualifies? | Tested? |
|---|---|---:|---:|---:|---:|:---:|:---:|
| 98. Before the RBI | 1 day | 0.4% | 1.0% | 0.46 | 6 of 10 | no | no |
| 98. Before the RBI | 2 days | 1.2% | 1.8% | 0.66 | 6 of 10 | no | no |

Fit years only (17 Sep 2007 to 2016), round 5's machine on Bank Nifty: long the Bank Nifty future over the last 1 or 2 Indian trading days before each RBI policy announcement (59 in the fit years), flat otherwise, net of round 5's costs and carry, beyond Bank Nifty itself. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 34 ran nothing from 2017; the bar there would have been p below 0.05 / 98 = 0.000510.
<!-- end:round34 -->

[`results/round34/report.md`](results/round34/report.md) is written by [`scripts/round3/r34report.py`](scripts/round3/r34report.py) from the JSON files beside it.

- **Nothing there.** Holding the day before earned 0.4% a year beyond Bank Nifty on 2007 to 2016 (t 0.46), and the two days before 1.2% (t 0.66). Before costs it was 1.0% to 1.8%. Nothing qualified, so nothing was tested.

---

## Round 35: shares added to the Nifty 50

When a share joins the Nifty 50, every fund that tracks the index has to buy it at the close before the change takes effect, whatever the price (Shleifer 1986). NSE Indices announces the change two to six weeks ahead, so a trader who buys after the announcement and sells to those funds may be paid for supplying the shares. The plan was committed first ([`docs/round35_plan.md`](docs/round35_plan.md), `19fe8dd`), then the code and its tests, the data check, an amendment, the data check again and the fit.

### The protocol

- **One idea, 2 grid points (99):** buy each added share at the close of the first trading day after the announcement and sell it at the close of the last trading day before it joins (when index funds buy), or the day before that, against a short Nifty position of the same value. Open additions share capital equally; the book is flat between them. Round 8's share prices and stock costs, and round 5's Nifty futures costs.
- **Data:** 666 of NSE Indices' notices from 2007 to 2026, read for the Nifty 50's own section (also named "CNX Nifty" and "S&P CNX Nifty" over the years). A share announced again before it joins is one addition. A share must have traded on 60 of the 80 days before the announcement, which drops companies that list on the day they join.
- **Bar:** 99 tests in all, so p below 0.05 / 99 = 0.000505.
- **The data check failed first, then passed after an amendment.** The first check placed 26 of the 29 fit-year additions (10.3% missing, over the 10% limit). Two of the three were old names that no later notice prints with a symbol (IDFC in 2009 and Sesa Goa in 2010); a committed amendment entered those two symbols by hand, each checked against NSE's share file on its announcement day, before any return was read. The third, Reliance Capital in January 2009, was announced five days before it joined and stays dropped by the rule. The second check placed 28 of 29 fit-year additions and all 28 test-year ones. Holding periods run from 1 to 7 weeks.

### Results

<!-- begin:round35 -->
| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? | Tested? |
|---|---|---:|---:|---:|---:|:---:|:---:|
| 99. Buy the additions | Sell at the funds' close | 1.1% | 2.5% | 0.26 | 4 of 8 | no | no |
| 99. Buy the additions | Sell the day before | −0.9% | 0.3% | −0.24 | 3 of 8 | no | no |

Fit years only (2009 to 2016), round 8's share prices and costs: buy each share added to the Nifty 50 at the close after the announcement and sell it at the close where index funds buy it (or the day before), against a short Nifty position of the same value (28 additions in the fit years), flat between additions, beyond Nifty. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 35 ran nothing from 2017; the bar there would have been p below 0.05 / 99 = 0.000505.
<!-- end:round35 -->

[`results/round35/report.md`](results/round35/report.md) is written by [`scripts/round3/r35report.py`](scripts/round3/r35report.py) from the JSON files beside it.

- **Nothing there.** Selling at the funds' close earned 1.1% a year beyond Nifty on 2009 to 2016 (t 0.26, up in 4 of 8 years); selling a day earlier lost 0.9%. Before costs it was 2.5% and 0.3%. Nothing qualified, so nothing was tested.

## Round 36: shares entering the F&O ban

When the open interest in a stock's futures and options passes 95% of its market-wide limit, NSE bars any new futures or options position in it until the open interest falls below 80%, so traders can only close. A ban marks a crowded trade that has to unwind, and if the crowd was short, unwinding means buying. The idea is mine. The plan was committed first ([`docs/round36_plan.md`](docs/round36_plan.md), `c8d6416`), then the code and its tests, the data check and the fit.

### The protocol

- **One idea, 4 grid points (100):** buy each share at the close of the first day it is on NSE's ban list and sell it 5 or 10 trading days later, against a short Nifty position of the same value; either every entry, or only shares that fell over the 5 days before. Open entries share capital equally; the book is flat between them. Round 8's share prices and stock costs, round 5's Nifty futures costs and round 35's book. There is no short side, because new futures shorts are barred during a ban.
- **Data:** NSE's daily ban list for each trading day from December 2008 to 16 December 2026 (4,425 of 4,426 files; 6 May 2025 is missing). An entry is a symbol on a day's list that was not on the last list read. A share must have traded on 60 of the 80 days before the entry.
- **Bar:** 100 tests in all, so p below 0.05 / 100 = 0.000500.
- **The data check passed.** It placed all 633 fit-year entries and 1,586 of 1,590 test-year ones; 4 in December 2026 had no share file yet for their exit day.

### Results

<!-- begin:round36 -->
| Idea | Setting | Entries | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|---:|:---:|
| 100. Buy into the ban | 5 days, every entry | 633 | −4.7% | 16.2% | −0.42 | 2 of 8 | no |
| 100. Buy into the ban | 5 days, only after a fall | 305 | −3.3% | 10.7% | −0.34 | 2 of 8 | no |
| 100. Buy into the ban | 10 days, every entry | 633 | −3.1% | 10.1% | −0.23 | 4 of 8 | no |
| 100. Buy into the ban | 10 days, only after a fall | 305 | −9.3% | 2.1% | −0.74 | 2 of 8 | no |

Fit years only (2009 to 2016), round 8's share prices and costs: buy each share at the close of the first day it is in NSE's F&O ban and sell it 5 or 10 trading days later, against a short Nifty position of the same value (633 ban entries in the fit years), flat between entries, beyond Nifty. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 36 ran nothing from 2017; the bar there would have been p below 0.05 / 100 = 0.000500.
<!-- end:round36 -->

[`results/round36/report.md`](results/round36/report.md) is written by [`scripts/round3/r36report.py`](scripts/round3/r36report.py) from the JSON files beside it.

- **Costs take all of it.** Before costs, buying every entry for 5 days earned 16.2% a year beyond Nifty on 2009 to 2016 (t 1.46). These are small, volatile shares bought and sold within a week, and after costs every setting lost money (−3.1% to −9.3% a year, up in at most 4 of 8 years). Nothing qualified, so nothing was tested.

## Round 37: shares dropped from the Nifty 50

The other side of round 35. When a share leaves the Nifty 50, every index fund has to sell it at the close before the change takes effect. In the US, shares dropped from the S&P 500 fall into that close and then recover most of the fall over the following weeks (Chen, Noronha and Singal 2004), so a buyer at that close may be paid for taking the shares off the funds' hands. The plan was committed first ([`docs/round37_plan.md`](docs/round37_plan.md), `59b869b`), then the code and its tests, the data check and the fit.

### The protocol

- **One idea, 2 grid points (101):** buy each dropped share at the close of the last trading day before its effective date (where index funds sell it) and sell it 10 or 20 trading days later, against a short Nifty position of the same value. Open deletions share capital equally; the book is flat between them. Round 35's notices, symbols and book, round 8's share prices and stock costs, and round 5's Nifty futures costs.
- **Data:** round 35's 666 notices, read for the rows after "being excluded" in the Nifty 50's section. A share must have traded on 60 of the 80 days before the announcement. A share that stops trading before the exit (HDFC Ltd., merged into HDFC Bank in 2023) can't be held and is dropped under its own reason.
- **Bar:** 101 tests in all, so p below 0.05 / 101 = 0.000495.
- **The data check passed.** It placed 26 of the 28 fit-year deletions (Satyam and Reliance Petroleum in 2009 have no symbol in any notice) and 28 of the 29 test-year ones, the 29th being HDFC Ltd.

### Results

<!-- begin:round37 -->
| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 101. Buy the deletions | Hold 10 days | 2.5% | 3.5% | 0.62 | 3 of 8 | no |
| 101. Buy the deletions | Hold 20 days | −1.1% | 0.0% | −0.22 | 3 of 8 | no |

Fit years only (2009 to 2016), round 8's share prices and costs: buy each share dropped from the Nifty 50 at the close where index funds sell it and sell it 10 or 20 trading days later, against a short Nifty position of the same value (26 deletions in the fit years), flat between deletions, beyond Nifty. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 37 ran nothing from 2017; the bar there would have been p below 0.05 / 101 = 0.000495.
<!-- end:round37 -->

[`results/round37/report.md`](results/round37/report.md) is written by [`scripts/round3/r37report.py`](scripts/round3/r37report.py) from the JSON files beside it.

- **Nothing there.** Holding for 10 days earned 2.5% a year beyond Nifty on 2009 to 2016 (t 0.62, up in 3 of 8 years); holding for 20 days lost 1.1%. Before costs it was 3.5% and 0.0%. Nothing qualified, so nothing was tested.

## Round 38: long-term losers

De Bondt and Thaler (1985) found that US shares with the worst returns over the previous three to five years beat the best ones over the next few years, as investors overreact to a long run of bad news. Nothing earlier used a share's return two to three years back, and a rule that slow trades little. The plan was committed first ([`docs/round38_plan.md`](docs/round38_plan.md), `6755d2d`), then the code and its tests, the data check and the fit.

### The protocol

- **One idea, 2 grid points (102):** round 8's machine through round 17's monthly returns. Each month end, the score is minus a share's return over months t−35 to t−12 (skipping the last 12, where momentum works the other way), with at least 20 of those 24 months valid; buy the N = 20 or 40 shares with the highest score among the 200 most traded, against a short Nifty position of the same value.
- **Bar:** 102 tests in all, so p below 0.05 / 102 = 0.000490.
- **The data check passed.** The first score is at the end of October 2010; from December 2010 to November 2016 at least 184 of the 200 shares had a score every month.

### Results

<!-- begin:round38 -->
| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 102. Long-term losers | N = 20 | −22.3% | −20.1% | −2.11 | 0 of 7 | no |
| 102. Long-term losers | N = 40 | −16.2% | −14.1% | −2.06 | 0 of 7 | no |

Fit years only (November 2010 to 2016, the first month end with three years of share files behind it), round 8's machine: each month end, buy in equal weights the N of the 200 most traded shares with the worst return over months t−35 to t−12, against a short Nifty position of the same value, beyond the market. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 38 ran nothing from 2017; the bar there would have been p below 0.05 / 102 = 0.000490.
<!-- end:round38 -->

[`results/round38/report.md`](results/round38/report.md) is written by [`scripts/round3/r38report.py`](scripts/round3/r38report.py) from the JSON files beside it.

- **The losers kept losing.** Buying the 20 worst shares of the last two to three years lost 22.3% a year beyond the market from November 2010 to 2016 (t −2.11, down in all 7 years); with 40 shares it lost 16.2% (t −2.06). Before costs the losses were 20.1% and 14.1%. In India over these years, long-term losers went on falling rather than recovering. A rule that buys them can't qualify, so nothing was tested. The opposite rule is a new idea, and round 39 tests it as one.

## Round 39: long-term winners

The opposite of round 38, and chosen **because of** round 38's fit: buy the shares with the best returns over months t−35 to t−12, which is momentum over two to three years. A rule picked after seeing 2010 to 2016 will tend to look good there, so the fit years were not a fair check of this one; only the test years could have been. The plan says so ([`docs/round39_plan.md`](docs/round39_plan.md), `6db1ee5`), and it was committed before this rule was run, then the code and its tests, the data check and the fit.

### The protocol

- **One idea, 2 grid points (103):** round 38's machine with its score's sign flipped; buy the N = 20 or 40 shares with the best return over months t−35 to t−12 among the 200 most traded, against a short Nifty position of the same value.
- **Bar:** 103 tests in all, so p below 0.05 / 103 = 0.000485.
- **The data check passed**, as round 38's did, on the same shares and month ends.

### Results

<!-- begin:round39 -->
| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 103. Long-term winners | N = 20 | −1.6% | 0.6% | −0.32 | 3 of 7 | no |
| 103. Long-term winners | N = 40 | 0.3% | 2.3% | 0.09 | 3 of 7 | no |

Fit years only (November 2010 to 2016, the first month end with three years of share files behind it), round 8's machine: each month end, buy in equal weights the N of the 200 most traded shares with the best return over months t−35 to t−12, against a short Nifty position of the same value, beyond the market. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 39 ran nothing from 2017; the bar there would have been p below 0.05 / 103 = 0.000485.
<!-- end:round39 -->

[`results/round39/report.md`](results/round39/report.md) is written by [`scripts/round3/r39report.py`](scripts/round3/r39report.py) from the JSON files beside it.

- **Nothing there either.** The winners earned −1.6% and 0.3% a year beyond the market on late 2010 to 2016 (t −0.32 and 0.09, up in 3 of 7 years), so nothing was tested. Round 38's losers lost money even after allowing for their strong tie to the market (a beta near 0.9, against 0.05 for the winners), and the winners show no matching gain. The mirror of a losing rule is not a winning one.

## Round 40: after a split or bonus issue

Ikenberry, Rankine and Stice (1996) found that US shares kept beating the market for a year after a split, as if investors were slow to take in the good news it signals. Indian companies split shares and issue bonus shares often. Round 40 planned to buy each share in round 8's universe at the close of its ex-date and hold it for 60 or 120 trading days against a short Nifty position. The plan was committed first ([`docs/round40_plan.md`](docs/round40_plan.md), `2ea1180`), then the code and its tests and the data check.

### The protocol

- **One idea, 2 grid points (104):** round 8's split and bonus events from Yahoo Finance, each placed on its ex-date by round 8's own rule; buy if the share was among the 200 most traded at the month end before; sell 60 or 120 trading days later; round 35's book with round 8's delisting loss.
- **Bar:** 104 tests in all, so p below 0.05 / 104 = 0.000481.
- **Survivorship check.** Yahoo has no record of some delisted shares, so the plan bounded the splits it might miss by the daily moves beyond 40% that round 8 left in place on shares in the universe, and set the limit at 10% of the placed events.

### Results

<!-- begin:round40 -->
| Years | Events in the universe | Placed | Left-over moves beyond 40% | As a share of placed | Limit |
|---|---:|---:|---:|---:|---:|
| 2009 to 2016 | 92 | 86 | 36 | 42% | 10% |
| 2017 to 2026 | 119 | 115 | 25 | 22% | 10% |

The data check failed, so nothing was fitted or tested. Idea 104 still counts, so the bar for later rounds is set by 104 tests (p below 0.05 / 104 = 0.000481).
<!-- end:round40 -->

[`results/round40/report.md`](results/round40/report.md) is written by [`scripts/round3/r40report.py`](scripts/round3/r40report.py) from the JSON file beside it.

- **The data check failed, and the reason matters more than the result.** The left-over moves are not mainly delisted shares. Many are splits and bonus issues of large companies that are still listed and that Yahoo does not record, such as HDFC in 2010, Titan in 2011 and Bajaj Finance in 2016 and 2025; the others are demergers, crashes and rebounds. So Yahoo's list misses a large share of Indian splits, and a rule built on it would trade an incomplete, uneven sample. A clean test needs NSE's or BSE's own record of corporate actions, which this repo does not have. No amendment was made, because any rule for telling a missed split from a crash or a demerger by its price move alone would be chosen after seeing these moves.

## Rounds 41 and 42: stock futures against their share

In India a short seller can rarely borrow shares, so most short selling goes through stock futures, and a future can trade above or below its share by more than the interest between now and expiry. Round 41 asked whether that gap says something about the share. Miller (1977) argued that where short selling is hard, prices reflect the optimists, so the shares many would like to short are dear and later fall. That suggests buying the futures that are dear against their share and selling the cheap ones. Round 10 had tested the spread between a stock's two nearest futures (idea 61), but no round had compared a future with its own share. The plan was committed first ([`docs/round41_plan.md`](docs/round41_plan.md), `a473f78`), then the code and its tests, the data check and the fit.

That side lost money in the fit years, by a lot, so round 42 tried the other side, saying in its plan ([`docs/round42_plan.md`](docs/round42_plan.md), `a8f35a7`) that it was chosen after seeing round 41's fit. Its fit years were no longer evidence and could only pick a basket size; the test years were still unseen. Round 42 also added a condition: the rule had to make money on the futures' own prices, because round 10's way of handling corporate actions added about 0.3% a month to the cheap side in the fit years.

### The protocol

- **Two ideas, 2 grid points each (105 and 106):** round 10's monthly long-short book of stock futures, from the day after each monthly expiry to the next, with round 10's costs. The score is the log of the period contract's price over the share's close in round 8's share file on the expiry day; every future in a period has the same expiry, so the interest rate drops out of the ranking. A score beyond ±5% is taken as a mismatch and dropped. N = 10 or 20 a side.
- **Bar:** 106 tests in all, so p below 0.05 / 106 = 0.000472.

### Results

<!-- begin:round41 -->
| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 105. Buy dear futures, sell cheap ones | N = 10 | −21.2% | −17.3% | −2.33 | 1 of 5 | no |
| 105. Buy dear futures, sell cheap ones | N = 20 | −19.1% | −15.3% | −3.28 | 0 of 5 | no |
| 106. Buy cheap futures, sell dear ones (chosen after 105's fit) | N = 10 | 13.8% | 17.3% | 1.54 | 4 of 5 | no |
| 106. Buy cheap futures, sell dear ones (chosen after 105's fit) | N = 20 | 11.3% | 15.3% | 1.94 | 4 of 5 | no |

Fit years only (expiries July 2016 to December 2020), round 10's machine: on each monthly expiry day, score each stock future by the log of its next contract's price over its share's close, then buy the N with one end of the score and sell the N with the other until the next expiry, beyond the market. The data check found the share's close for 100% of the futures and dropped 0.5% of the scores as beyond ±5%. Before costs, idea 106 is idea 105 reversed. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so neither round ran anything from 2021; the bar there would have been p below 0.05 / 106 = 0.000472.
<!-- end:round41 -->

[`results/round41/report.md`](results/round41/report.md) is written by [`scripts/round3/r41report.py`](scripts/round3/r41report.py) from the JSON files beside it and in `results/round42/`; [`scripts/round3/r42split.py`](scripts/round3/r42split.py) writes the split of the cheap side's gain into `results/round42/split.json`.

- **The gap between a future and its share does carry information, but it points away from Miller's argument, and not strongly enough to pass.** Dear futures lagged cheap ones by about 15% a year before costs in 2016 to 2020. Flipped, after costs, the cheap side made 11% to 14% a year beyond the market with 4 of 5 years up, but its t of 1.54 and 1.94 fell short of 2. So neither round ran anything from 2021.
- **The cheap side's gain came from the futures closing their gap to the share, not from the shares.** *Added after round 43:* in round 42's fit years the cheap futures beat the dear ones by 1.14% a month, but their shares did 0.12% a month worse. At the signal the cheap futures stood 1.9% further below their shares than the dear ones, and a future ends at its share's price on expiry, so most of the gain was that gap closing; dividends due before expiry, which a future already allows for, likely explain the part that did not. So the score says little about the shares themselves, and the shares' small lag fits Miller's argument after all. An earlier version of this section guessed at crowded leveraged buying instead, which these numbers do not support.

## Round 43: how much a stock's futures trade against its share

Far more rupees change hands in most Indian stock futures than in the shares themselves, and most of that trading is short-term and leveraged. Round 43 asked whether the stocks where that trading is heaviest, against the share's own trading, do worse. The side, buying the least traded and selling the most, was chosen with rounds 41 and 42 in mind, whose dear futures lagged in the same fit years; the plan says so ([`docs/round43_plan.md`](docs/round43_plan.md), `205532c`). The futures values come from the same NSE files as round 10, reread for the rupees traded (`VAL_INLAKH` in the old files and `TtlTrfVal`, in rupees, in the new ones; the two agree on RELIANCE across the July 2024 change).

### The protocol

- **One idea, 2 grid points (107):** round 10's monthly long-short book of stock futures. The score is minus the log of the rupees traded in a symbol's stock futures over the 20 F&O file days up to the expiry day, over the rupees traded in its share over the same days (round 8's files, at least 15 days with trading). Buy the N highest, sell the N lowest, N = 10 or 20.
- **Bar:** 107 tests in all, so p below 0.05 / 107 = 0.000467.

### Results

<!-- begin:round43 -->
| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 107. Little futures trading against the share's | N = 10 | −7.3% | −3.4% | −0.62 | 2 of 5 | no |
| 107. Little futures trading against the share's | N = 20 | 0.3% | 4.2% | 0.05 | 2 of 5 | no |

Fit years only (expiries July 2016 to December 2020), round 10's machine: on each monthly expiry day, buy the N stock futures with the least rupees traded in the futures over the last 20 days against the rupees traded in the share, sell the N with the most, until the next expiry, beyond the market. The data check scored 99.9% of the futures. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 43 ran nothing from 2021; the bar there would have been p below 0.05 / 107 = 0.000467.
<!-- end:round43 -->

[`results/round43/report.md`](results/round43/report.md) is written by [`scripts/round3/r43report.py`](scripts/round3/r43report.py) from the JSON files beside it.

- **How heavily a stock's futures trade says nothing useful about it.** Before costs the two settings made −3.4% and 4.2% a year, with t below 1, and only 2 of 5 years up after costs. So the pattern in rounds 41 and 42 is about where the future is priced, not how busy it is.

## Round 44: the futures' gap taken at the close where the book trades

Round 42's cheap stock futures beat the dear ones in the fit years mostly because a future closes its gap to its share by expiry. Round 42 measured the gap on the expiry day and traded a day later, so part of it might have closed in between. Round 44, chosen after seeing that split and saying so in its plan ([`docs/round44_plan.md`](docs/round44_plan.md), `9afef80`), measured the gap at the close where the book trades. Its fit years had been seen through rounds 41 and 42, so they could only pick a basket size; the test years had not.

### The protocol

- **One idea, 2 grid points (108):** round 42's book (round 10's machine, buy the N futures cheapest against their share, sell the N dearest, round 10's costs), with the gap taken on the day after the expiry, at the close where the book buys and sells. N = 10 or 20.
- **Test condition:** as in round 42, a frozen rule would also have had to make money on the futures' own prices.
- **Bar:** 108 tests in all, so p below 0.05 / 108 = 0.000463.

### Results

<!-- begin:round44 -->
| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 107. Little futures trading against the share's | N = 10 | 13.2% | 17.0% | 1.41 | 4 of 5 | no |
| 107. Little futures trading against the share's | N = 20 | 6.5% | 10.3% | 1.05 | 4 of 5 | no |

Fit years only (expiries July 2016 to December 2020), round 10's machine: on the day after each monthly expiry, buy at the close the N stock futures cheapest against their share's close that day and sell the N dearest, until the next expiry, beyond the market. The data check found the share's close for 100% of the futures and dropped 0.4% of the gaps as beyond ±5%. At N = 10 the cheap futures stood 2.4% further below their shares than the dear ones; they beat them by 1.21% a month before costs, while their shares did 1.04% a month worse. At N = 20 the cheap futures stood 1.7% further below their shares than the dear ones; they beat them by 0.73% a month before costs, while their shares did 0.92% a month worse. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 44 ran nothing from 2021; the bar there would have been p below 0.05 / 108 = 0.000463.
<!-- end:round44 -->

[`results/round44/report.md`](results/round44/report.md) is written by [`scripts/round3/r44report.py`](scripts/round3/r44report.py) from the JSON files beside it.

- **Measuring the gap where the book trades made it worse, not better.** The gap at entry was 2.4% at N = 10 and 1.7% at N = 20, and the futures still closed it, but the shares of the cheap futures then fell about 1% a month behind the dear ones' shares, which took back most of it. Some of that lag is likely the share's own closing price bouncing back, since the same close sets the gap and starts the share's return, so it is not a signal to trade either. After costs the t was 1.41 at best, so nothing was tested.

## Round 45: shares added to the Nifty Next 50

Round 35 found too few Nifty 50 additions to test well. The Nifty Next 50 (the CNX Nifty Junior until 2015) changes about three times as often, and the funds that track it, and the Nifty 100 and 200 baskets that hold it, have to buy its new members at the close before the change. The plan was committed first ([`docs/round45_plan.md`](docs/round45_plan.md), `876f90a`), then the code and its tests, the data check and the fit. The plan said in advance that index funds on the Next 50 were small before about 2018, so the fit years might show little.

### The protocol

- **One idea, 2 grid points (109):** buy each share announced for the Next 50 at the close of the first trading day after the announcement and sell it at the last close before it joins (where index funds buy) or a day earlier, against a short Nifty position of the same value. Round 35's notices, reader, book and costs.
- **Left out:** a share that the same notice drops from the Nifty 50, since the much larger Nifty 50 funds sell it.
- **Bar:** 109 tests in all, so p below 0.05 / 109 = 0.000459.

### Results

<!-- begin:round45 -->
| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 109. Buy the Nifty Next 50 additions | Sell at the funds' close | 0.2% | 2.0% | 0.06 | 4 of 8 | no |
| 109. Buy the Nifty Next 50 additions | Sell a day earlier | 0.0% | 1.7% | 0.01 | 4 of 8 | no |

Fit years only (2009 to 2016): buy each share announced for the Nifty Next 50 (the CNX Nifty Junior until 2015) at the close after the announcement and sell it at the close before it joins, or a day earlier, against a short Nifty position. The data check placed 61 of 65 additions in the fit years and 95 of 98 in the test years, and left out 8 and 20 shares that moved down from the Nifty 50. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 45 ran nothing from 2017; the bar there would have been p below 0.05 / 109 = 0.000459.
<!-- end:round45 -->

[`results/round45/report.md`](results/round45/report.md) is written by [`scripts/round3/r45report.py`](scripts/round3/r45report.py) from the JSON files beside it.

- **The Next 50's new members earned nothing in the fit years.** With 61 additions placed, the book made 0.2% a year beyond Nifty with a t of 0.06, and 2.0% before costs. So the forced buying at the Next 50's rebalance was not worth trading in 2009 to 2016, and nothing was tested.

## Round 46: residual momentum

Round 8's plain momentum (idea 48) lost money in India in 2009 to 2016. Plain momentum buys shares that rose with the market as much as shares that rose on their own news, so it loads on beta and crashes when the market turns. Ranking shares on the part of their return the market does not explain, scaled by how noisy it was, did better in the US and in most other markets (Blitz, Huij and Martens 2011; Blitz, Hanauer and Vidojevic 2020). The plan was committed first ([`docs/round46_plan.md`](docs/round46_plan.md), `d3b9b95`), then the code and its tests, the data check and the fit.

### The protocol

- **One idea, 2 grid points (110):** round 8's machine, buying each month end the N of the 200 most traded shares with the highest score, against a short Nifty position. The score regresses a share's daily return on Nifty's over months t−11 to t−1 and divides the intercept by the residuals' standard deviation. N = 20 or 40.
- **One stated difference from Blitz, Huij and Martens:** the regression uses the same 11 months as the score, not a separate 36 months, because the share files start in October 2007.
- **Bar:** 110 tests in all, so p below 0.05 / 110 = 0.000455.

### Results

<!-- begin:round46 -->
| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 110. Residual momentum | N = 20 | 3.3% | 5.9% | 0.61 | 4 of 8 | no |
| 110. Residual momentum | N = 40 | 3.3% | 5.7% | 0.83 | 4 of 8 | no |

Fit years only (2009 to 2016), round 8's machine: each month end, buy in equal weights the N of the 200 most traded shares whose daily return over months t−11 to t−1, regressed on Nifty's, had the highest intercept per unit of residual noise, against a short Nifty position of the same value, beyond the market. Round 8's plain momentum on the same shares and years made between −6.1% and −1.3% a year. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 46 ran nothing from 2017; the bar there would have been p below 0.05 / 110 = 0.000455.
<!-- end:round46 -->

[`results/round46/report.md`](results/round46/report.md) is written by [`scripts/round3/r46report.py`](scripts/round3/r46report.py) from the JSON files beside it.

- **Taking the market out helped, but not enough.** Residual momentum made 3.3% a year beyond the market where plain momentum lost 1% to 6%, and about 6% before costs, but its t was below 1 and only 4 of 8 years were up. It buys and sells 3.5 to 4 times its capital a year, and costs took about 2.5% a year. Nothing was tested.

## Round 47: residual momentum in stock futures

Round 46's residual momentum made 3.3% a year buying shares against Nifty, and costs took about 2.5% of it. Round 47, chosen after seeing that and saying so in its plan ([`docs/round47_plan.md`](docs/round47_plan.md), `dca7291`), ran the same score on round 10's book of stock futures, which buys and sells equal amounts and pays the lower futures costs. Round 10's fit years overlap round 46's only in 2016.

### The protocol

- **One idea, 2 grid points (111):** round 10's machine, buying each month the N stock futures whose share had the highest score and selling the N with the lowest. The score is round 46's, from round 8's share panel: over the 231 trading days that end 21 days before the signal, the intercept of the share's daily return on Nifty's divided by the residuals' standard deviation. N = 10 or 20.
- **Bar:** 111 tests in all, so p below 0.05 / 111 = 0.000450.

### Results

<!-- begin:round47 -->
| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 111. Residual momentum in stock futures | N = 10 | 15.7% | 19.6% | 1.45 | 2 of 5 | no |
| 111. Residual momentum in stock futures | N = 20 | 9.8% | 13.7% | 1.08 | 3 of 5 | no |

Fit years only (expiries July 2016 to December 2020), round 10's machine: on each monthly expiry day, buy the N stock futures whose share had the highest daily return beyond Nifty per unit of its own noise over the 231 trading days ending a month before, sell the N with the lowest, until the next expiry, beyond the market. The data check found a median of 175 scored stocks a period, and at least 136. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 47 ran nothing from 2021; the bar there would have been p below 0.05 / 111 = 0.000450.
<!-- end:round47 -->

[`results/round47/report.md`](results/round47/report.md) is written by [`scripts/round3/r47report.py`](scripts/round3/r47report.py) from the JSON files beside it.

- **Large in two years, negative in the others.** At N = 10 the book made 42% beyond the market in 2018 and 44% in 2019, when a few large shares kept rising while most of the market fell, and lost money in 2016 and 2020. So its 15.7% a year rests on two years, only 2 of 5 were up, and its t was 1.45. Nothing was tested.

## Round 48: pairs trading in stock futures

Every earlier round ranked shares once a month or traded an index. Pairs trading finds two shares whose prices have moved together and, when they drift apart, buys the one that fell behind and sells the one that ran ahead, betting that they meet again (Gatev, Goetzmann and Rouwenhorst 2006). In India a share can be sold short for more than a day only through its future, so the rule trades stock futures. The plan was committed first ([`docs/round48_plan.md`](docs/round48_plan.md), `b193a34`), then the code and its tests, the data check, the fit and the frozen rule, and the one test.

### The protocol

- **One idea, 2 grid points (112):** the distance method on the shares with a stock future. Each month end, the n pairs whose scaled total return indices stayed closest over the last 250 trading days are formed. Over the next 126 trading days a pair opens the day after its gap passes 2 formation standard deviations and closes the day after the two cross, at the end of the 126 days, or when either share loses its future. Six monthly portfolios run at once. n = 10 or 20.
- **Prices and costs:** the book uses the shares' daily returns, not their futures', which adds a little noise, and charges round 10's stock futures costs on both legs at opening and closing and again at each monthly expiry while a pair is open.
- **Bar:** 112 tests in all, so p below 0.05 / 112 = 0.000446.

### Results

<!-- begin:round48 -->
| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Pair trades | Qualifies? |
|---|---|---:|---:|---:|---:|---:|:---:|
| 112. Pairs trading | n = 10 pairs | 5.1% | 8.8% | 2.52 | 5 of 5 | 917 | yes |
| 112. Pairs trading | n = 20 pairs | 1.5% | 5.2% | 0.81 | 4 of 5 | 1714 | no |

Fit months November 2016 to December 2020. Each month end, the n pairs of shares with a stock future whose scaled total return indices stayed closest over 250 trading days are formed; for 126 trading days a pair opens the day after its gap passes 2 standard deviations and closes the day after the two cross. Six monthly portfolios run at once. Returns are the shares', costs round 10's stock futures costs with a roll at each expiry. The data check found a median of 195 eligible shares at each formation. A setting qualifies with a Newey-West t of at least 2 and more than half its years up; the qualifying setting with the best Sharpe ratio was frozen.

| Frozen rule | Period | Beyond Nifty a year | Sharpe | One-sided p | Years up | Passes? |
|---|---|---:|---:|---:|---:|:---:|
| n = 10 pairs | 2021 to 16 Dec 2026 | −3.2% | −0.87 | 0.951 | 1 of 6 | no |
| twice the costs | 2021 to 2026 | −6.6% | −1.81 | 1.000 | 1 of 6 | |
| | 2021 to 2023 | −3.3% | −0.87 | 0.852 | 1 of 3 | |
| | 2024 on | −3.1% | −0.86 | 0.950 | 0 of 3 | |

Run once on the test years with the fit's beta. The bar was p below 0.05 / 112 = 0.000446. As a description only, the frozen rule made 0.2% a year before costs on the test years (1090 pair trades), against 8.8% on the fit years.
<!-- end:round48 -->

[`results/round48/report.md`](results/round48/report.md) is written by [`scripts/round3/r48report.py`](scripts/round3/r48report.py) from the JSON files beside it.

- **The best fit of any Indian rule so far, and it failed on the test years.** With 10 pairs the rule made money in all 5 fit years, 5.2% a year beyond the market with a t of 2.5, so it was frozen. From 2021 it lost 3.2% a year and was up in only 1 of 6 years. Before costs it made 0.2% a year from 2021 against 8.8% in the fit years, so the gap between paired shares stopped closing in a way worth trading, as Do and Faff (2010) found in the US after 2002.

## Round 49: residual reversal in stock futures

Plain one-month reversal failed on shares in round 8 (idea 51), and a five-day reversal failed in futures (idea 64). Most of a share's monthly move is the market's, and Blitz, Huij, Lansdorp and Verbeek (2013) found reversal much stronger once the market's part is taken out. Round 49 tested that on round 10's book of stock futures, with round 47's machinery. The plan was committed first ([`docs/round49_plan.md`](docs/round49_plan.md), `a41b66e`).

### The protocol

- **One idea, 2 grid points (113):** round 10's machine, buying each month the N stock futures whose share fell most against Nifty over the last 21 trading days and selling the N that rose most. A share's beta and residual noise come from the 231 trading days before those 21, its recent residual return is its return less beta times Nifty's, and the score is minus that divided by the noise. N = 10 or 20.
- **Bar:** 113 tests in all, so p below 0.05 / 113 = 0.000442.

### Results

<!-- begin:round49 -->
| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 113. Residual reversal in stock futures | N = 10 | 1.1% | 5.0% | 0.11 | 3 of 5 | no |
| 113. Residual reversal in stock futures | N = 20 | 1.5% | 5.3% | 0.18 | 3 of 5 | no |

Fit years only (expiries July 2016 to December 2020), round 10's machine: on each monthly expiry day, buy the N stock futures whose share fell most against Nifty over the last 21 trading days, after taking out its beta and scaling by its own noise over the 231 trading days before, sell the N that rose most, until the next expiry, beyond the market. The data check found a median of 175 scored stocks a period, and at least 136. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 49 ran nothing from 2021; the bar there would have been p below 0.05 / 113 = 0.000442.
<!-- end:round49 -->

[`results/round49/report.md`](results/round49/report.md) is written by [`scripts/round3/r49report.py`](scripts/round3/r49report.py) from the JSON files beside it.

- **About 5% a year before costs, about 1% after.** The book made 5.0% and 5.3% a year before costs on the fit years, with t-values below 0.7, and trading every month cost about 4% a year. Nothing qualified, so nothing was tested.

## Round 50: four stock-futures signals combined

Four scores on round 10's book of stock futures had pointed the right way on the fit years without reaching a t of 2: betting against beta (idea 75), lottery stocks (76), residual momentum (111) and residual reversal (113). None had been run on 2021 onwards. Weak signals that are not closely related add up when mixed, which is how most quant managers combine factors (Asness, Moskowitz and Pedersen 2013). Round 50, chosen after seeing the parts' fits and saying so in its plan ([`docs/round50_plan.md`](docs/round50_plan.md), `3206f67`), averaged their ranks with no fitted weights.

### The protocol

- **One idea, 2 grid points (114):** round 10's machine, buying each month the N stock futures with the highest average rank on the four scores and selling the N with the lowest. Each score is exactly as its round defined it, and its rank among the shares with all four scores is divided by their number. N = 10 or 20.
- **Bar:** 114 tests in all, so p below 0.05 / 114 = 0.000439.

### Results

<!-- begin:round50 -->
| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---|---:|---:|---:|---:|---:|:---:|
| 114. Four signals combined | N = 10 | 27.1% | 30.9% | 2.18 | 4 of 5 | −0.73 | yes |
| 114. Four signals combined | N = 20 | 24.5% | 28.3% | 3.24 | 5 of 5 | −0.76 | yes |

Fit years (expiries July 2016 to December 2020), round 10's machine: on each monthly expiry day, buy the N stock futures with the highest average rank on four scores (low 60-day beta, small largest daily gain, residual momentum, residual reversal) and sell the N with the lowest, until the next expiry, beyond the market. The data check found a median of 175 stocks with all four scores, and one period with none. A setting qualifies with a Newey-West t of at least 2 and more than half its years up; the qualifying setting with the best Sharpe ratio was frozen. The parts' fits were known when this round was planned, so the fit years were not blind.

| Frozen rule | Period | Beyond Nifty a year | Sharpe | One-sided p | Years up | Passes? |
|---|---|---:|---:|---:|---:|:---:|
| N = 20 | 2021 to 16 Dec 2026 | 0.5% | 0.03 | 0.470 | 2 of 6 | no |
| twice the costs | 2021 to 2026 | −3.4% | −0.22 | 0.688 | 1 of 6 | |
| | 2021 to 2023 | 5.9% | 0.41 | 0.277 | 1 of 3 | |
| | 2024 on | −5.0% | −0.32 | 0.719 | 1 of 3 | |

Run once on the test years with the fit's beta. The bar was p below 0.05 / 114 = 0.000439. As a description only, the frozen rule made 3.1% a year before costs on the test years, against 28.3% on the fit years.
<!-- end:round50 -->

[`results/round50/report.md`](results/round50/report.md) is written by [`scripts/round3/r50report.py`](scripts/round3/r50report.py) from the JSON files beside it.

- **A strong fit, and nothing on the test years.** With 20 futures a side the mix made 24.5% a year beyond the market on 2016 to 2020, up in all 5 years with a t of 3.2, so it was frozen. From 2021 it made 0.5% a year, up in 2 of 6 years, with a p of 0.47. It made 5.9% a year in 2021 to 2023 and lost 5.0% a year from 2024.
- **Much of the fit came from leaning against the market.** The book sold high-beta futures and bought low-beta ones, so it moved against the market with a beta of −0.76, and the fit's return counts what it earned after adding that market exposure back. Before that adjustment it lost 2.2% a year on the test years.

## Round 51: selling index options on their last day

Since 2020, Indian retail traders have bought weekly index options in huge numbers, most heavily on expiry day, and SEBI's studies found that most of them lose money. If their buying makes the last day's options dear, a seller who takes the other side for that one day should earn it. Round 51 sold the at-the-money straddle at the close before each weekly expiry and held it to expiry, using round 9's data. The plan was committed first ([`docs/round51_plan.md`](docs/round51_plan.md), `0e57602`). Round 9 had already held weekly straddles through every last day from 2016 to 2026, so those days were not unseen; this trade's entry, holding and costs differ, and the test years would have been run only once.

### The protocol

- **One idea, 3 grid points (115):** for each weekly Nifty or Bank Nifty expiry, sell the expiring call and put at the strike nearest the index at the close of the trading day before, hold them to expiry with no hedge, and settle against the index close. Grid: Nifty's weekly options, Bank Nifty's, or both.
- **Costs:** round 9's option charges and slippage on the two sold legs. Returns per rupee of index notional, summed over each month's weeks, with no market adjustment.
- **Bar:** 115 tests in all, so p below 0.05 / 115 = 0.000435.

### Results

<!-- begin:round51 -->
| Idea | Options | Weeks | Return a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|---:|:---:|
| 115. Selling options on their last day | Nifty weekly | 98 | −0.9% | 0.1% | −0.33 | 1 of 2 | no |
| 115. Selling options on their last day | Bank Nifty weekly | 240 | 1.2% | 2.2% | 0.55 | 2 of 5 | no |
| 115. Selling options on their last day | both | 338 | −0.2% | 0.8% | −0.09 | 1 of 5 | no |

Fit years only (weekly expiries to December 2020: Bank Nifty from June 2016, Nifty from February 2019): at the close of the trading day before each weekly expiry, sell the expiring at-the-money call and put and hold them to expiry with no hedge, per rupee of index notional, summed over each month's weeks, net of round 9's option costs, with no market adjustment. The data check priced all 338 fit weeks. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 51 ran nothing from 2021; the bar there would have been p below 0.05 / 115 = 0.000435.
<!-- end:round51 -->

[`results/round51/report.md`](results/round51/report.md) is written by [`scripts/round3/r51report.py`](scripts/round3/r51report.py) from the JSON files beside it.

- **The last day's options were not dear on the fit years.** Before costs, selling Bank Nifty's last-day straddle made 2.2% a year of notional with a t of 1.0, and Nifty's made 0.1%. Costs turned Nifty's into a loss. Nothing qualified, so 2021 onwards, when retail option buying grew most, was not run.

## Round 52: plain momentum in stock futures

Plain twelve-month momentum (Jegadeesh and Titman 1993) failed on shares bought against Nifty in round 8 (idea 48), and round 47 tried its residual form on round 10's book of stock futures. The plain form had never been run on the futures book, which can sell the losers too. Momentum indices on Indian shares did very well from 2021 to 2024, which is public and was part of why this was chosen. The plan was committed first ([`docs/round52_plan.md`](docs/round52_plan.md), `0926f6a`).

### The protocol

- **One idea, 2 grid points (116):** round 10's machine, buying each month the N stock futures whose share rose most over the 231 trading days that end a month before and selling the N that rose least. A share needs returns on 80% of those days. N = 10 or 20.
- **Bar:** 116 tests in all, so p below 0.05 / 116 = 0.000431.

### Results

<!-- begin:round52 -->
| Idea | Setting | Beyond Nifty a year | Before costs | Newey-West t | Years up | Skipped | Qualifies? |
|---|---|---:|---:|---:|---:|---:|:---:|
| 116. Momentum in stock futures | N = 10 | 13.7% | 16.7% | 0.77 | 2 of 5 | 11 of 54 | no |

Fit years only (expiries July 2016 to December 2020), round 10's machine: on each monthly expiry day, buy the N stock futures whose share rose most over the 231 trading days ending a month before, sell the N that rose least, until the next expiry, beyond the market. Round 10's share returns start in May 2016, so the first year of periods had too little history: the data check found 20% of periods with under 80 scored stocks, which dropped N = 20 as the plan said, and N = 10 skipped those periods. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of its periods skipped. No setting qualified, so round 52 ran nothing from 2021; the bar there would have been p below 0.05 / 116 = 0.000431.
<!-- end:round52 -->

[`results/round52/report.md`](results/round52/report.md) is written by [`scripts/round3/r52report.py`](scripts/round3/r52report.py) from the JSON files beside it.

- **A planning slip cost this round its first year.** Round 10's share returns start in May 2016, so a twelve-month score had no history for the first 11 fit periods. Round 8's share panel, which starts in 2007, would have avoided that; the plan named round 10's returns, so the round was run as written. The data check failed, N = 20 was dropped, and N = 10 skipped 11 of 54 periods, too many to qualify.
- **It was weak anyway.** In the periods it traded, N = 10 made 13.7% a year beyond the market with a t of 0.77 and 2 of 5 years up. Nothing was tested.

## Round 53: rotating among the futures signals

Rounds 48 and 50 fitted well on 2016 to 2020 and failed from 2021, as if what worked had changed. Signals that did well over the past year tend to keep doing well for a while ("factor momentum", Ehsani and Linnainmaa 2022; Gupta and Kelly 2019), so round 53 held each month only those of five stock-futures signals whose own recent returns were positive. The plan was committed first ([`docs/round53_plan.md`](docs/round53_plan.md), `46b1e3b`), and said that the signals' fits were known and that round 50 had run four of them together on 2021 onwards.

### The protocol

- **One idea, 2 grid points (117):** five signals on round 10's book, 20 futures a side each: betting against beta (60-day), lottery stocks, residual momentum, residual reversal and plain momentum. Each period, hold the average of those whose net returns over the previous L periods summed above zero, and nothing if none did. L = 6 or 12.
- **No market adjustment.** After round 50, the return is judged as it is, with beta fixed at 0.
- **Bar:** 117 tests in all, so p below 0.05 / 117 = 0.000427.

### Results

<!-- begin:round53 -->
| Idea | Lookback | Periods | Return a year | Before costs | Newey-West t | Years up | Held | Qualifies? |
|---|---|---:|---:|---:|---:|---:|---:|:---:|
| 117. Rotating among the futures signals | 6 periods | 49 | 2.9% | 10.3% | 0.39 | 4 of 5 | 47% | no |
| 117. Rotating among the futures signals | 12 periods | 43 | 6.3% | 8.3% | 0.76 | 2 of 4 | 51% | no |

Fit years only (expiries to December 2020; the rotation starts once every signal has its lookback behind it), round 10's machine with 20 futures a side for each of five signals: betting against beta, lottery stocks, residual momentum, residual reversal and plain momentum. Each period the rotation holds the average of the signals whose net returns over the lookback summed above zero; Held is the share of signal-periods held. Returns are net of round 10's costs with no market adjustment. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 53 ran nothing from 2021; the bar there would have been p below 0.05 / 117 = 0.000427.
<!-- end:round53 -->

[`results/round53/report.md`](results/round53/report.md) is written by [`scripts/round3/r53report.py`](scripts/round3/r53report.py) from the JSON files beside it.

- **Rotating did not help on the fit years.** It made 2.9% a year with a 6-period lookback and 6.3% with a 12-period one, with t-values below 0.8. Before costs the two made 10.3% and 8.3%, so costs again took most of it. Nothing qualified, so nothing was tested.

## Round 54: shares in the month they usually pay a dividend

Shares tend to rise in the months they are expected to pay a dividend, judged by whether they paid one in the same month a year earlier (the "dividend month premium", Hartzmark and Solomon 2013). Indian companies mostly pay once a year, so the month is easy to predict. Round 54 bought those shares' futures each month against Nifty futures. The plan was committed first ([`docs/round54_plan.md`](docs/round54_plan.md), `053b757`), before any dividend date was downloaded.

### The protocol

- **One idea, 2 grid points (118):** each of round 10's monthly periods, buy the stock futures of every share that went ex-dividend in the same calendar window a year earlier (or both one and two years earlier), in equal rupees, and sell Nifty futures of the same value. Fewer than 5 such shares and the period is skipped.
- **Dividend dates** are Yahoo's ex-dividend dates for each futures symbol, fetched once from `query1.finance.yahoo.com`. A share with no Yahoo history is never held.
- **No market adjustment**, and at most 10% of periods skipped, as in round 10.
- **Bar:** 118 tests in all, so p below 0.05 / 118 = 0.000424.

### Results

<!-- begin:round54 -->
| Idea | Shares held | Return a year | Before costs | Newey-West t | Years up | Skipped | Mean held | Qualifies? |
|---|---|---:|---:|---:|---:|---:|---:|:---:|
| 118. Dividend month | Paid a year earlier | −3.5% | −1.3% | −0.95 | 2 of 5 | 14 of 54 | 22.1 | no |
| 118. Dividend month | Paid one and two years earlier | −6.0% | −4.3% | −2.06 | 2 of 5 | 21 of 54 | 16.2 | no |

Fit years only (expiries July 2016 to December 2020), round 10's monthly periods. Each period buys the stock futures of every share that went ex-dividend in the same calendar window a year earlier (or both one and two years earlier), in equal rupees, and sells Nifty futures of the same value; a period with fewer than 5 such shares is skipped and counts as zero. Returns are net of round 10's stock futures costs and Nifty futures costs, with no market adjustment. Yahoo had a dividend history for 187 of the 232 futures symbols in the fit years. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of periods skipped; the data check showed that neither setting could, and neither did. Round 54 ran nothing from 2021; the bar there would have been p below 0.05 / 118 = 0.000424.
<!-- end:round54 -->

[`results/round54/report.md`](results/round54/report.md) is written by [`scripts/round3/r54report.py`](scripts/round3/r54report.py) from the JSON files beside it.

- **The idea failed its own data check.** Most Indian dividends fall in July to September, so a quarter or more of the monthly periods had fewer than 5 expected payers, more than round 10's 10% limit. Neither setting could qualify, and the fit showed nothing worth having anyway: both lost money after costs (3.5% and 6.0% a year) and before them (1.3% and 4.3%). Nothing was tested.

## Round 55: weights learned from past months

Round 50 averaged four stock-futures signals with equal weights. It fitted well on 2016 to 2020 and lost money from 2021, and fixed weights cannot follow a change. Round 55 let the data set the weights as it went: each month, regress the period's futures returns on the four signals' ranks across stocks, and score stocks with the average of every earlier month's slopes (the Fama-MacBeth forecast of Lewellen 2015). The plan was committed first ([`docs/round55_plan.md`](docs/round55_plan.md), `b1fb04f`), and said that round 50 had run these four signals together on 2021 onwards.

### The protocol

- **One idea, 2 grid points (119):** round 50's four signals (60-day betting against beta, lottery stocks, residual momentum, residual reversal) as centred ranks, weighted by the mean of every earlier period's cross-sectional regression slopes once there are 12. Round 10's book, long the N highest and short the N lowest, N = 10 or 20.
- **No market adjustment.** The return is judged as it is.
- **Bar:** 119 tests in all, so p below 0.05 / 119 = 0.000420.

### Results

<!-- begin:round55 -->
| Idea | N a side | Periods | Return a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|---:|---:|:---:|
| 119. Weights learned from past months | 10 | 41 | 4.6% | 8.5% | 0.27 | 2 of 4 | −0.68 | no |
| 119. Weights learned from past months | 20 | 41 | 7.2% | 11.1% | 0.49 | 2 of 4 | −0.73 | no |

Fit years only (expiries to December 2020, from the first period with 12 earlier periods of slopes), round 10's machine. Each period, each stock's centred ranks on four signals (60-day betting against beta, lottery stocks, residual momentum and residual reversal) are weighted by the average of every earlier period's cross-sectional regression slopes; the book is long the N highest and short the N lowest. Returns are net of round 10's costs with no market adjustment; Beta is to the Nifty future. The learned weights at the end of 2020 were 0.39, 0.96, 0.77 and 0.48 percentage points a period from the bottom to the top rank, in that order. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of periods skipped. No setting qualified, so round 55 ran nothing from 2021; the bar there would have been p below 0.05 / 119 = 0.000420.
<!-- end:round55 -->

[`results/round55/report.md`](results/round55/report.md) is written by [`scripts/round3/r55report.py`](scripts/round3/r55report.py) from the JSON files beside it.

- **Learned weights did no better than equal ones.** The book made 4.6% a year with 10 futures a side and 7.2% with 20, with t-values below 0.5, on the 41 periods after the warm-up. Its beta of about −0.7 cost it in a rising market. The weights it learned by 2020 were all positive, so it ended up close to round 50's equal mix. Nothing qualified, so nothing was tested.

## Round 56: switching among Indian ETFs and gold

Rounds 5 and 6 timed the Nifty by its own trend and rotated among sector indices; none of them could hold gold, which tends to rise when Indian shares fall. Round 56 held, each month, the one or two of four NSE-listed ETFs with the best recent returns, and only if they beat cash ("dual momentum", Antonacci 2014; Moskowitz, Ooi and Pedersen 2012). Anyone can buy these ETFs, so it is the simplest rule here a person could follow. The plan was committed first ([`docs/round56_plan.md`](docs/round56_plan.md), `f5aee06`), before any ETF price was downloaded.

### The protocol

- **One idea, 4 grid points (120):** Nifty BeES, Junior BeES (Nifty Next 50), Bank BeES and Gold BeES, adjusted for splits and dividends, from Yahoo. At each month end, hold the top K by the past L months' return, each only if it beat 6.5% a year over those months; L = 6 or 12, K = 1 or 2. Traded at the next day's close, with 0.1% slippage a side plus Indian ETF charges.
- **Judged over cash** at 6.5% a year, so a rule must beat a deposit, not just a rising market.
- **Data check:** Yahoo's prices had three splits it showed on the wrong days (19 to 23 December 2019 for three ETFs, and two days in October 2010 for Nifty BeES). Per the plan those days took the matching index's move, or zero for Gold BeES. Junior BeES's jump on 19 May 2009, the day after the election rally, also took the index's move.
- **Bar:** 120 tests in all, so p below 0.05 / 120 = 0.000417.

### Results

<!-- begin:round56 -->
| Idea | Lookback | Held | Months | Over cash a year | Before costs | Sharpe | Newey-West t | Years up | Gold held | Qualifies? |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| 120. Dual momentum among ETFs and gold | 6 months | 1 | 105 | 10.0% | 10.7% | 0.58 | 1.90 | 6 of 9 | 26% | no |
| 120. Dual momentum among ETFs and gold | 6 months | 2 | 105 | 6.5% | 6.9% | 0.49 | 1.47 | 5 of 9 | 14% | no |
| 120. Dual momentum among ETFs and gold | 12 months | 1 | 99 | 3.1% | 3.6% | 0.20 | 0.61 | 4 of 9 | 26% | no |
| 120. Dual momentum among ETFs and gold | 12 months | 2 | 99 | 2.7% | 3.0% | 0.23 | 0.60 | 3 of 9 | 15% | no |

Fit years only (months to December 2016). At each month end the rule holds the top 1 or 2 of Nifty BeES, Junior BeES, Bank BeES and Gold BeES by their past return, each only if it beat 6.5% a year over the same months, from the next day's close; returns are over that cash rate, net of ETF trading costs. Yahoo's history of these ETFs starts in January 2009, so the first months the code counted (from April or October 2008) held nothing and count as zero. Gold held is the share of days in Gold BeES. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 56 ran nothing from 2017; the bar there would have been p below 0.05 / 120 = 0.000417.
<!-- end:round56 -->

[`results/round56/report.md`](results/round56/report.md) is written by [`scripts/round3/r56report.py`](scripts/round3/r56report.py) from the JSON files beside it.

- **The best setting came close to the fit bar and nowhere near the test bar.** Holding the single best ETF by its 6-month return beat cash by 10.0% a year, with a Sharpe ratio of 0.58 and a t of 1.90, just under 2. Without the empty months before Yahoo's data starts it would have been 11.8% and t 1.92 (a description only), still short. Twelve-month lookbacks did much worse. Even a qualifying fit at a Sharpe near 0.6 would need about twice that to pass on ten test years at this bar. Nothing was tested.

## Round 57: index prices pulled toward max pain

Option sellers lose least if the index settles at the strike where option buyers' total payout is smallest ("max pain"). Prices of optioned stocks cluster at strikes on US expiry days through option hedging (Ni, Pearson and Poteshman 2005; Avellaneda and Lipkin 2003), and Indian traders watch max pain closely. Round 57 bought or sold index futures toward max pain in the last days before each expiry. The plan was committed first ([`docs/round57_plan.md`](docs/round57_plan.md), `7e85342`), before any open interest was read.

### The protocol

- **One idea, 4 grid points (121):** for every Nifty and Bank Nifty option expiry, D = 1 or 3 trading days before it, find max pain from that day's open interest by strike (re-read from NSE's daily F&O files), and go long the near-month index future if max pain is above the index by more than a threshold (0 or 0.5%), short if below, until the expiry's close. Each index has half the capital.
- **Judged as it is,** since the book is long or short futures.
- **Bar:** 121 tests in all, so p below 0.05 / 121 = 0.000413.

### Results

<!-- begin:round57 -->
| Idea | Days before | Threshold | Trades | Won | Return a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| 121. Toward max pain | 1 | 0.0% | 322 | 40% | −10.0% | −6.9% | −3.88 | 0 of 5 | no |
| 121. Toward max pain | 1 | 0.5% | 111 | 34% | −4.7% | −3.6% | −3.07 | 0 of 5 | no |
| 121. Toward max pain | 3 | 0.0% | 322 | 42% | −4.4% | −1.3% | −0.69 | 1 of 5 | no |
| 121. Toward max pain | 3 | 0.5% | 159 | 45% | 0.2% | 1.7% | 0.04 | 2 of 5 | no |

Fit years only (expiries June 2016 to December 2020), every Nifty and Bank Nifty option expiry. D trading days before each expiry, the rule finds the strike where option buyers' total payout would be smallest (max pain) from that day's open interest, and buys the near-month index future if max pain is above the index by more than the threshold, or sells it if below, until the expiry's close. Each index has half the capital; returns are net of index futures costs with no market adjustment. Won is the share of trades that made money after costs. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. No setting qualified, so round 57 ran nothing from 2021; the bar there would have been p below 0.05 / 121 = 0.000413.
<!-- end:round57 -->

[`results/round57/report.md`](results/round57/report.md) is written by [`scripts/round3/r57report.py`](scripts/round3/r57report.py) from the JSON files beside it.

- **The index moved away from max pain, not toward it.** Trading toward max pain on the day before expiry lost 10.0% a year after costs and 6.9% before them, with a t of −3.88, no year up and only 40% of 322 trades winning. Three days out the pull was absent either way. Nothing qualified, so nothing was tested. The opposite trade on the last day is a new idea chosen after seeing these fit years, and round 58 tests it as such.

## Round 58: index futures away from max pain

Round 57 found that on the day before an option expiry the Nifty and Bank Nifty moved away from max pain, not toward it, on 2016 to 2020. That reversed rule was chosen after seeing those years, so round 58 counted it as a new idea, froze it with nothing tuned, and tested it once on expiries from 2021 on ([`docs/round58_plan.md`](docs/round58_plan.md), `6c67820`).

### The protocol

- **One frozen rule (122):** on the trading day before each Nifty and Bank Nifty option expiry, sell the near-month index future if max pain is above the index's close and buy it if below; close at the expiry's close. Half the capital per index, round 5's index futures costs.
- **Judged as it is,** since the book is long or short futures.
- **Bar:** 122 tests in all, so p below 0.05 / 122 = 0.000410.

### Results

<!-- begin:round58 -->
| 122. Away from max pain, 2021 to Nov 2026 | Return a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The test, after costs** | 0.3% | 0.06 | 0.438 | 4 of 6 |
| Before costs | 3.7% | 0.72 | 0.022 | 6 of 6 |
| Twice the costs | −3.1% | −0.60 | 0.949 | 1 of 6 |
| 2021 to 2023 | −0.5% | −0.08 | 0.564 | 1 of 3 |
| 2024 on | 1.1% | 0.33 | 0.231 | 3 of 3 |
| Nifty alone | 1.4% | 0.25 | 0.264 | 3 of 6 |
| Bank Nifty alone | −0.8% | −0.10 | 0.589 | 2 of 6 |
| Fit years 2016 to 2020, after costs (seen before the rule was chosen) | 3.9% | 0.72 | 0.067 | 4 of 5 |

473 trades on the test years, 52% of them making money after costs. The rule passes only with p below 0.05 / 122 = 0.000410, a positive mean and more than half its years up; it did not pass.
<!-- end:round58 -->

[`results/round58/report.md`](results/round58/report.md) is written by [`scripts/round3/r58report.py`](scripts/round3/r58report.py) from the JSON files beside it.

- **The pattern held before costs but costs ate it.** From 2021 the rule made 3.7% a year before costs, up in all 6 years with p 0.022, but after costs only 0.3% a year (t 0.16), because with weekly expiries it trades about 80 times a year and each round trip costs about 0.08% to 0.09%. It came nowhere near the bar.

## Round 59: stock futures and max pain

Rounds 57 and 58 found that on the day before an index option expiry the index moved away from max pain, but an index gives only two bets per expiry and costs took the gain. NSE's stock options expire monthly on about 180 shares at once, so round 59 built a long-short book of stock futures around each share's own max pain, with the direction left to the fit ([`docs/round59_plan.md`](docs/round59_plan.md), `f257484`).

### The protocol

- **One idea, 4 grid points (123):** D = 1 or 3 trading days before each monthly stock expiry, find each share's max pain from its option open interest (at least 5 strikes with open interest on each side), buy the near-month futures of the 20 shares whose max pain is furthest toward (or away from) the future's close and sell the 20 at the other end, and close at the expiry's close. Round 10's stock futures costs on both sides.
- **Judged as it is,** long less short.
- **Bar:** 123 tests in all, so p below 0.05 / 123 = 0.000407.

### Results

<!-- begin:round59 -->
| Idea | Days before | Direction | Return a year | Before costs | t before costs | Sharpe | Newey-West t | Years up | Months up | Qualifies? |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|:---:|
| 123. Stocks and max pain | 1 | toward | −10.4% | −6.6% | −4.07 | −2.86 | −6.35 | 0 of 5 | 22% | no |
| 123. Stocks and max pain | 1 | away | 2.8% | 6.6% | 4.07 | 0.78 | 1.74 | 4 of 5 | 57% | no |
| 123. Stocks and max pain | 3 | toward | −7.7% | −3.9% | −1.23 | −1.16 | −2.39 | 1 of 5 | 33% | no |
| 123. Stocks and max pain | 3 | away | 0.1% | 3.9% | 1.23 | 0.02 | 0.04 | 3 of 5 | 46% | no |

Fit years only (monthly stock expiries July 2016 to December 2020, 54 months). D trading days before each expiry, each share's max pain comes from its option open interest; the book buys the near-month futures of the 20 shares whose max pain is furthest in the chosen direction from the future's close and sells the 20 at the other end, closing at the expiry's close. Returns are long less short, net of round 10's stock futures costs on both sides, with no market adjustment. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. No setting qualified, so round 59 ran nothing from 2021; the bar there would have been p below 0.05 / 123 = 0.000407.
<!-- end:round59 -->

[`results/round59/report.md`](results/round59/report.md) is written by [`scripts/round3/r59report.py`](scripts/round3/r59report.py) from the JSON files beside it.

- **Shares move away from max pain on the last day too, and strongly.** Before costs, the book away from max pain made 6.6% a year from one day a month, with a t of 4.07, on 2016 to 2020. Costs of about 0.32% a month cut that to 2.8% and a t of 1.74, below the fit's t of 2, so nothing was frozen and the test years are still unseen for this idea.

## Round 60: away from max pain with fewer shares

Round 59's book away from max pain kept only 2.8% of its 6.6% a year once costs were paid. Costs are the same per rupee however many shares are held, so if shares further from max pain move more, a book of fewer, more extreme shares should keep more. This idea was chosen after round 59's fit, so it counts as new; only the number of shares a side was fitted ([`docs/round60_plan.md`](docs/round60_plan.md), `73dcbcf`).

### The protocol

- **One idea, 3 grid points (124):** round 59's book, away from max pain on the day before expiry, with 5, 10 or 20 shares a side.
- **Bar:** 124 tests in all, so p below 0.05 / 124 = 0.000403.

### Results

<!-- begin:round60 -->
| Idea | Shares a side | Return a year | Before costs | Sharpe before costs | Sharpe | Newey-West t | Years up | Months up | Qualifies? |
|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| 124. Away from max pain, fewer shares | 5 | 2.6% | 6.5% | 0.71 | 0.29 | 0.64 | 3 of 5 | 54% | no |
| 124. Away from max pain, fewer shares | 10 | 2.6% | 6.5% | 1.16 | 0.47 | 1.00 | 3 of 5 | 54% | no |
| 124. Away from max pain, fewer shares | 20 | 2.8% | 6.6% | 1.82 | 0.78 | 1.74 | 4 of 5 | 57% | no |

Fit years only (monthly stock expiries July 2016 to December 2020), which round 59 had already used. On the trading day before each expiry, the book buys the near-month futures of the shares whose max pain is furthest below the future's close and sells those whose max pain is furthest above it, closing at the expiry's close, net of round 10's stock futures costs. No setting qualified, so round 60 ran nothing from 2021; the bar there would have been p below 0.05 / 124 = 0.000403.
<!-- end:round60 -->

[`results/round60/report.md`](results/round60/report.md) is written by [`scripts/round3/r60report.py`](scripts/round3/r60report.py) from the JSON files beside it.

- **The move is spread across shares, not bunched at the extremes.** Before costs every book made about 6.5% a year, so fewer shares only added noise: the Sharpe ratio before costs fell from 1.82 with 20 a side to 0.71 with 5. Nothing qualified.

## Round 61: the month's winners on the last day

A share trades above its max pain mostly when it has risen since its options were written, so rounds 59 and 60 may have found that the month's winners keep winning on the day before expiry. Round 61 scored shares by their own rise instead, which needs no option data and covers every share with futures. It was chosen after rounds 59 and 60's fit years, so it counts as new ([`docs/round61_plan.md`](docs/round61_plan.md), `26c22b8`).

### The protocol

- **One idea, 4 grid points (125):** on the trading day before each monthly stock expiry, buy the near-month futures of the 20 or 40 shares that rose most since the last expiry (or over 5 days) and sell those that rose least, closing at the expiry's close. Round 10's costs and corporate-action rule.
- **Bar:** 125 tests in all, so p below 0.05 / 125 = 0.0004.

### Results

<!-- begin:round61 -->
| Idea | Look-back | Shares a side | Return a year | Before costs | Sharpe before costs | Newey-West t | Years up | Months skipped | Qualifies? |
|---|---|---:|---:|---:|---:|---:|---:|---:|:---:|
| 125. The month's winners, last day | the month | 20 | 4.1% | 8.0% | 1.44 | 1.50 | 4 of 5 | 0 | no |
| 125. The month's winners, last day | the month | 40 | 3.2% | 5.9% | 2.15 | 2.52 | 4 of 5 | 15 | no |
| 125. The month's winners, last day | 5 days | 20 | 1.6% | 5.5% | 1.05 | 0.77 | 3 of 5 | 0 | no |
| 125. The month's winners, last day | 5 days | 40 | −0.4% | 2.4% | 0.88 | −0.34 | 1 of 5 | 15 | no |

Fit years only (monthly stock expiries July 2016 to December 2020, 54 months). On the trading day before each expiry, the book buys the near-month futures of the shares that rose most over the look-back and sells those that rose least, closing at the expiry's close, net of round 10's stock futures costs. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped (a month needs 4 times the shares a side). No setting qualified, so round 61 ran nothing from 2021; the bar there would have been p below 0.05 / 125 = 0.000400.
<!-- end:round61 -->

[`results/round61/report.md`](results/round61/report.md) is written by [`scripts/round3/r61report.py`](scripts/round3/r61report.py) from the JSON files beside it.

- **The month's winners do keep winning on the last day, before costs.** Ranked by the whole month, 20 shares a side made 8.0% a year before costs and 4.1% after (t 1.50); 40 a side had a t of 2.52 after costs but too few shares in 15 of 54 months, so it could not qualify. The same cost of about 0.32% a month stops it.

## Round 62: four weak edges held together

Rounds 12, 56, 59 and 61 each found returns that were real before costs or modest after them, but none was strong enough alone. Their trades barely overlap: one sells option premium over the month, two trade stock futures on the last day before expiry, and one holds an ETF or gold. Round 62 held all four in one book, each run by its own round's code with its setting fixed, weighted by its fit-year volatility. The four were picked after their fit years had been seen, so the book counts as a new idea and pays for its place in the bar ([`docs/round62_plan.md`](docs/round62_plan.md), `3456b21`).

### The protocol

- **One idea, no grid (126):** A, round 12's short delta-hedged straddles on the 20 stocks with the dearest options; B, round 59's stock futures away from max pain on the day before expiry, 20 a side; C, round 61's month's winners on the day before expiry, 20 a side; D, round 56's switch among Nifty, Junior, Bank and Gold BeES (6-month look-back, the top one), over cash. Each part keeps its own round's costs.
- **Weights:** the inverse of each part's monthly volatility on July 2016 to December 2020, adding up to 1. The book qualified there (4.1% a year, Sharpe 1.21, t 2.79, 4 of 5 years up) and its weights were frozen in `55903d5` before the test ran.
- **Bar:** 126 tests in all, so p below 0.05 / 126 = 0.000397. One test, January 2021 to November 2026.

### Results

<!-- begin:round62 -->
| Part | Weight | Fit: return a year | Fit: Sharpe | Test: return a year | Test: Sharpe | Test: years up |
|---|---:|---:|---:|---:|---:|---:|
| A. Selling the dearest stock straddles (round 12) | 0.14 | 7.3% | 0.63 | 4.0% | 0.73 | 3 of 6 |
| B. Away from max pain, last day (round 59) | 0.46 | 2.8% | 0.78 | 4.6% | 1.16 | 5 of 6 |
| C. The month's winners, last day (round 61) | 0.30 | 4.1% | 0.74 | 6.4% | 1.50 | 6 of 6 |
| D. Switching among Indian ETFs and gold (round 56) | 0.10 | 5.7% | 0.34 | 13.1% | 0.73 | 4 of 6 |
| **The book** | 1.00 | **4.1%** | **1.21** | **5.9%** | **1.70** | **6 of 6** |

The book by calendar year, after costs:

| 2021 | 2022 | 2023 | 2024 | 2025 | 2026 |
|---:|---:|---:|---:|---:|---:|
| 10.5% | 3.6% | 5.6% | 1.4% | 7.2% | 7.4% |

| Check | Return a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The test, as frozen** | **5.9%** | **1.70** | **0.0003** | **6 of 6** |
| 2021 to 2023 only | 6.4% | 1.82 | 0.0022 | 3 of 3 |
| 2024 on only | 5.4% | 1.56 | 0.0211 | 3 of 3 |
| Costs 1.25 times | 4.8% | 1.39 | 0.0023 | 6 of 6 |
| Costs 1.5 times | 3.7% | 1.08 | 0.0130 | 5 of 6 |
| Costs twice | 1.6% | 0.45 | 0.1707 | 4 of 6 |
| B and C ranked a day earlier | 5.8% | 1.63 | 0.0006 | 6 of 6 |

Weights are each part's inverse volatility on the fit years (July 2016 to December 2020), frozen in `results/round62/frozen.json` before the test ran. The test is January 2021 to November 2026, 71 months, after each part's own costs. It passes with a positive mean, more than half its years up and a one-sided Newey-West p (6 lags) below 0.05 / 126 = 0.000397. The book's worst month lost 1.9% and its deepest fall was 3.4%. Returns are per rupee of notional; margin is not modelled. Every row but the first is a description run after the test; B and C's returns were 0.91 correlated on the test months (0.45 on the fit years).
<!-- end:round62 -->

[`results/round62/report.md`](results/round62/report.md) is written by [`scripts/round3/r62report.py`](scripts/round3/r62report.py) from the JSON files beside it; the cost and timing rows come from [`scripts/round3/r62diag.py`](scripts/round3/r62diag.py).

- **Judged again under the stricter rules, it does not pass.** After round 62, [`docs/METHOD.md`](docs/METHOD.md) made every round trade at the close after its signal, since daily closing prices cannot fill a trade at the close they are read from. B and C broke that rule. Traded at the next close, the book earns 5.8% a year with a p of 0.00055, above the bar of 0.000397 ([`results/round62/rejudged.json`](results/round62/rejudged.json)). Part B's idea also came from rounds 57 and 58, and round 58 had already tested max pain on these test years.
- **As run, the book passed its one test, the first rule in 62 rounds to do so.** It earned 5.9% a year after costs on 2021 to 2026, with a Sharpe of 1.70 and a one-sided p of 0.0003 against a bar of 0.0004, and rose in all six years. Both halves of the test made money.
- **It is thin against costs.** At 1.5 times the costs it still earns 3.7% a year (p 0.013), but at twice the costs it earns 1.6% (p 0.17). Most of its trading is in stock futures, where a round trip costs about 0.32% a month for the long-short book, so real fills matter more than anything else.
- **Two of the parts are close to one bet.** B and C were 0.45 correlated on the fit years and 0.91 on the test: a share far above its max pain is usually a share that rose that month. Together they gave about two thirds of the book's return on the test, so the book is less diversified than its four names suggest.
- **The last-day signal does not need the last close.** B and C rank shares at the close of the day before expiry, the same close they trade at. Ranked a day earlier and traded from the next close, the book still earns 5.8% a year (p 0.0006), so the result does not hang on seeing a price before acting on it.
- **What it is not.** Returns are per rupee of notional, with no margin, financing or capacity limit modelled; the parts were chosen after their own fits; and 6 years is a short test. So it now runs on paper: each weekday evening a GitHub workflow downloads NSE's files, rebuilds the four parts with the research code and commits the ledger and the day's orders to [`paper/round62/`](paper/round62/), counting from January 2027 ([`docs/paper62.md`](docs/paper62.md)). Replayed on January to November 2026, the paper code matches the research to within 0.2% in any month.

## Round 63: changes in call and put implied volatility

The first round under the point-in-time rules of [`docs/METHOD.md`](docs/METHOD.md). An, Ang, Bali and Cakici (2014) found that US stocks whose at-the-money call implied volatility rose most over the month go on to earn more, and those whose put volatility rose most earn less. Round 63 asked whether NSE's stock options say the same ([`docs/round63_plan.md`](docs/round63_plan.md), `82cd4c8`).

### The protocol

- **One idea, 6 grid points (127):** on each monthly stock expiry day, the change since the last expiry day in each stock's at-the-money call and put implied volatility. Scores: call change less put change, call change alone, or put change reversed. From the next day's close, round 10's book buys the near futures of the N highest scores and sells the N lowest, held to the next expiry, N = 10 or 20.
- **Bar:** 127 tests in all, so p below 0.05 / 127 = 0.000394, with METHOD.md's bootstrap and cost checks.

### Results

<!-- begin:round63 -->
| Idea | Score | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|---:|:---:|
| 127. Implied volatility changes | Call change less put change | 10 | −11.7% | −7.9% | −1.61 | 0 of 5 | no |
| 127. Implied volatility changes | Call change less put change | 20 | −2.6% | 1.3% | −0.61 | 1 of 5 | no |
| 127. Implied volatility changes | Call change | 10 | 4.6% | 8.5% | 0.61 | 3 of 5 | no |
| 127. Implied volatility changes | Call change | 20 | −6.2% | −2.3% | −0.87 | 3 of 5 | no |
| 127. Implied volatility changes | Put change, reversed | 10 | −10.6% | −6.7% | −1.22 | 2 of 5 | no |
| 127. Implied volatility changes | Put change, reversed | 20 | −6.9% | −3.1% | −0.89 | 1 of 5 | no |

Fit years only (monthly stock expiries July 2016 to December 2020, 54 months), beyond the market as round 10 measures it. Signals are read at each expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. None qualified, so round 63 ran nothing from 2021; the bar there would have been p below 0.05 / 127 = 0.000394.
<!-- end:round63 -->

[`results/round63/report.md`](results/round63/report.md) is written by [`scripts/round3/r63report.py`](scripts/round3/r63report.py) from the JSON files beside it.

- **Option traders' volatility changes do not lead Indian stocks.** No setting had a positive t on the fit years after costs except call changes with 10 stocks a side (4.6% a year, t 0.61). Before costs the best was 8.5% a year with a t of 1.12, and the paper's combined score lost 7.9% a year with 10 a side. Nothing qualified, so nothing was tested.

## Round 64: realised volatility against implied volatility

Bali and Hovakimian (2009) found that US stocks whose recent realised volatility is high against their option-implied volatility earn more the next month. Round 64 ranked NSE stock futures on the same gap, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round64_plan.md`](docs/round64_plan.md), `bf556d0`).

### The protocol

- **One idea, 4 grid points (128):** on each monthly expiry day, a stock's realised volatility over the last 21 or 63 trading days less its at-the-money implied volatility. From the next day's close, round 10's book buys the near futures of the N highest gaps and sells the N lowest, held to the next expiry, N = 10 or 20, judged beyond the market.
- **Bar:** 128 tests in all, so p below 0.05 / 128 = 0.000391, with the bootstrap and cost checks.

### Results

<!-- begin:round64 -->
| Idea | Days | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|---:|:---:|
| 128. Realised less implied volatility | 21 | 10 | 15.5% | 19.4% | 2.14 | 4 of 5 | yes |
| 128. Realised less implied volatility | 21 | 20 | 6.7% | 10.5% | 1.30 | 3 of 5 | no |
| 128. Realised less implied volatility | 63 | 10 | −5.5% | −1.8% | −0.86 | 1 of 5 | no |
| 128. Realised less implied volatility | 63 | 20 | −6.1% | −2.3% | −1.37 | 1 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **−6.1%** | **−0.38** | **0.8576** | **2 of 6** |
| Twice the costs | −10.0% | −0.62 | 0.9585 | 2 of 6 |
| 2021 to 2023 | −5.3% | −0.32 | 0.7841 | 1 of 3 |
| 2024 on | −7.0% | −0.43 | 0.7780 | 1 of 3 |
| Long side | 0.7% | 0.05 | 0.4559 | 3 of 6 |
| Short side | −8.0% | −0.58 | 0.9590 | 1 of 6 |

The bar is p below 0.05 / 128 = 0.000391 by both Newey-West and a block bootstrap (p 0.8520), with a positive mean at 1.5 times the costs; the rule fails.
<!-- end:round64 -->

[`results/round64/report.md`](results/round64/report.md) is written by [`scripts/round3/r64report.py`](scripts/round3/r64report.py) from the JSON files beside it. The shared book is [`scripts/round3/futbook.py`](scripts/round3/futbook.py).

- **It qualified on 2016 to 2020 and lost on 2021 to 2026.** With 21 days of realised volatility and 10 stocks a side it earned 15.5% a year beyond the market on the fit years (t 2.14), was frozen in `c9c884e`, and then lost 6.1% a year on the test, down in 4 of 6 years. Its short side, the stocks whose options looked dear against their recent moves, rose by more than the market. The 63-day version lost money even on the fit years, which suggests the 21-day result was a short-window accident.

## Round 65: idiosyncratic volatility in stock futures

Ang, Hodrick, Xing and Zhang (2006) found that stocks whose returns strayed furthest from the market's over the past month earn less afterwards. Round 65 bought the calmest NSE stock futures and sold the most erratic, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round65_plan.md`](docs/round65_plan.md)).

### The protocol

- **One idea, 4 grid points (129):** on each monthly expiry day, the standard deviation of a share's daily returns over 21 or 63 trading days once the Nifty future's moves are taken out. From the next day's close, round 10's book buys the near futures of the N calmest and sells the N most erratic, held to the next expiry, N = 10 or 20, judged beyond the market.
- **Bar:** 129 tests in all, so p below 0.05 / 129 = 0.000388, with the bootstrap and cost checks.

### Results

<!-- begin:round65 -->
| Idea | Days | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|---:|:---:|
| 129. Low idiosyncratic volatility | 21 | 10 | 26.3% | 30.2% | 2.05 | 3 of 5 | yes |
| 129. Low idiosyncratic volatility | 21 | 20 | 19.0% | 22.9% | 2.04 | 3 of 5 | yes |
| 129. Low idiosyncratic volatility | 63 | 10 | 35.3% | 39.1% | 2.18 | 4 of 5 | yes |
| 129. Low idiosyncratic volatility | 63 | 20 | 18.5% | 22.2% | 1.55 | 3 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **−3.6%** | **−0.17** | **0.6703** | **2 of 6** |
| Twice the costs | −7.5% | −0.36 | 0.8185 | 2 of 6 |
| 2021 to 2023 | −5.6% | −0.24 | 0.7480 | 1 of 3 |
| 2024 on | −1.6% | −0.08 | 0.5455 | 1 of 3 |
| Long side | −0.1% | −0.01 | 0.5117 | 4 of 6 |
| Short side | −6.4% | −0.33 | 0.8299 | 2 of 6 |

The bar is p below 0.05 / 129 = 0.000388 by both Newey-West and a block bootstrap (p 0.6787), with a positive mean at 1.5 times the costs; the rule fails.
<!-- end:round65 -->

[`results/round65/report.md`](results/round65/report.md) is written by [`scripts/round3/r65report.py`](scripts/round3/r65report.py) from the JSON files beside it.

- **Three of four settings qualified on 2016 to 2020, and the frozen one lost on 2021 to 2026.** With 63 days and 10 a side it earned 35.3% a year beyond the market on the fit years (t 2.18), frozen in `f336f55`, then lost 3.6% a year on the test, up in 2 of 6 years. The book leans strongly against the market (a beta of −0.78), so "beyond the market" adds back most of the Nifty's rise; in the test the short side, the erratic stocks, rose more than that hedge allowed for.
- **Lesson for the method.** Rounds 64 and 65 both qualified on 54 fit months and failed their test. A fit on 4½ years with a t just above 2 is weak evidence; the next rounds should look for ideas whose fit can use longer history.

## Round 66: three classic signals on eleven years of stock futures

Rounds 64 and 65 each qualified on 54 fit months and then lost money, so round 66 first downloaded NSE's daily F&O files back to January 2010 ([`scripts/round3/longfo.py`](scripts/round3/longfo.py)) and fitted on 131 monthly expiries, February 2010 to December 2020. It ran three of the most replicated stock signals on stock futures, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round66_plan.md`](docs/round66_plan.md)).

### The protocol

- **Three ideas, 6 grid points (130 to 132):** 12-month momentum skipping the last month (Jegadeesh and Titman 1993), lottery stocks avoided (minus the largest daily return in 21 days; Bali, Cakici and Whitelaw 2011), and nearness to the 52-week high (George and Hwang 2004). From the close after each expiry, round 10's book buys the N highest scores and sells the N lowest, held to the next expiry, N = 10 or 20, beyond the market.
- **Bar:** 132 tests in all, so p below 0.05 / 132 = 0.000379, with the bootstrap and cost checks.

### Results

<!-- begin:round66 -->
**130. Momentum**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 130. Momentum | 10 | 15.8% | 19.3% | 1.58 | 7 of 11 | no |
| 130. Momentum | 20 | 7.2% | 10.7% | 1.00 | 6 of 11 | no |

Fit years: monthly stock expiries February 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000379.

**131. Lottery stocks avoided**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 131. Lottery stocks avoided | 10 | 6.7% | 10.5% | 1.29 | 7 of 11 | no |
| 131. Lottery stocks avoided | 20 | 5.2% | 9.0% | 1.48 | 8 of 11 | no |

Fit years: monthly stock expiries February 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000379.

**132. Near the 52-week high**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 132. Near the 52-week high | 10 | 19.8% | 23.3% | 2.16 | 7 of 11 | yes |
| 132. Near the 52-week high | 20 | 12.7% | 16.3% | 1.65 | 6 of 11 | no |

Fit years: monthly stock expiries February 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **12.7%** | **0.55** | **0.0605** | **5 of 6** |
| Twice the costs | 8.8% | 0.39 | 0.1398 | 5 of 6 |
| 2021 to 2023 | 11.4% | 0.48 | 0.1661 | 2 of 3 |
| 2024 on | 13.9% | 0.64 | 0.0968 | 3 of 3 |
| Long side | 7.2% | 0.55 | 0.0661 | 5 of 6 |
| Short side | 1.3% | 0.07 | 0.4063 | 3 of 6 |

The bar is p below 0.05 / 132 = 0.000379 by both Newey-West and a block bootstrap (p 0.0664), with a positive mean at 1.5 times the costs; the rule fails.
<!-- end:round66 -->

[`results/round66/report.md`](results/round66/report.md) is written by [`scripts/round3/r66report.py`](scripts/round3/r66report.py) from the JSON files beside it.

- **The 52-week high held up out of sample, but not by enough.** It was the only signal to qualify on the eleven fit years (19.8% a year beyond the market, t 2.16). Frozen and run once on 2021 to November 2026 it earned 12.7% a year beyond the market with a Sharpe of 0.55, up in 5 of 6 years, both halves positive, and still 8.8% a year at twice the costs. Its p of 0.061 is far above the bar of 0.000379, so it fails. Most of the gain came from the long side, the shares nearest their highs.
- **Momentum and lottery stocks did not qualify** on the long fit (t 1.58 and 1.48 at best).
- **The longer fit helped.** This is the first rule since round 62 to make money on the test years, and the first from a fit longer than five years.
- **It now keeps a paper record too.** The frozen rule runs each weekday evening on NSE's new files, from January 2027 with no money in, in [`paper/round66/`](paper/round66/) ([`docs/paper62.md`](docs/paper62.md#round-66s-rule)).

## Round 67: put skew and futures carry on eleven years

Two more signals from option and futures prices, fitted on round 66's eleven years, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round67_plan.md`](docs/round67_plan.md), committed before round 66's fit ran).

### The protocol

- **Two ideas, 4 grid points (133, 134):** steep put skew avoided (the put nearest 95% of the future against the at-the-money call; Xing, Zhang and Zhao 2010), and futures carry (buy the stock futures whose next contract is cheapest against the near one; Koijen, Moskowitz, Pedersen and Vrugt 2018), with the direction set by the paper, not fitted. Round 10's book from the close after each expiry, N = 10 or 20, beyond the market.
- **Bar:** 134 tests in all, so p below 0.05 / 134 = 0.000373.

### Results

<!-- begin:round67 -->
**133. Steep put skew avoided**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 133. Steep put skew avoided | 10 | −4.3% | −0.7% | −0.99 | 3 of 11 | no |
| 133. Steep put skew avoided | 20 | −4.3% | −1.2% | −1.76 | 1 of 11 | no |

Fit years: monthly stock expiries February 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000373.

**134. Futures carry**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 134. Futures carry | 10 | 0.1% | 4.0% | 0.04 | 6 of 11 | no |
| 134. Futures carry | 20 | −0.7% | 3.1% | −0.21 | 4 of 11 | no |

Fit years: monthly stock expiries February 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000373.
<!-- end:round67 -->

[`results/round67/report.md`](results/round67/report.md) is written by [`scripts/round3/r67report.py`](scripts/round3/r67report.py) from the JSON files beside it.

- **Neither signal has anything in Indian stock futures.** Skew lost money on 2010 to 2020 (t −0.99 and −1.76), and too few stocks had liquid out-of-the-money puts in 2010 to score at all. Carry earned 0.1% a year with 10 a side; before costs it made 4.0% a year with a t of 0.98. Nothing qualified, so nothing was tested.

## Round 68: the put-call ratio and frog in the pan on eleven years

Two more signals on round 66's eleven years, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round68_plan.md`](docs/round68_plan.md)).

### The protocol

- **Two ideas, 4 grid points (135, 136):** a low put-call ratio of option open interest (after Pan and Poteshman 2006, direction fixed by the paper), and frog in the pan, momentum built from many small moves (Da, Gurun and Warachka 2014). Round 10's book from the close after each expiry, N = 10 or 20, beyond the market.
- **Bar:** 136 tests in all, so p below 0.05 / 136 = 0.000368.

### Results

<!-- begin:round68 -->
**135. Low put-call ratio**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 135. Low put-call ratio | 10 | −5.8% | −2.3% | −1.22 | 3 of 11 | no |
| 135. Low put-call ratio | 20 | −7.8% | −4.2% | −1.86 | 3 of 11 | no |

Fit years: monthly stock expiries February 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000368.

**136. Frog in the pan**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 136. Frog in the pan | 10 | 8.7% | 12.2% | 1.10 | 7 of 11 | no |
| 136. Frog in the pan | 20 | 3.7% | 7.2% | 0.59 | 7 of 11 | no |

Fit years: monthly stock expiries February 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000368.
<!-- end:round68 -->

[`results/round68/report.md`](results/round68/report.md) is written by [`scripts/round3/r68report.py`](scripts/round3/r68report.py) from the JSON files beside it.

- **Neither qualified.** A low put-call ratio lost money on 2010 to 2020 (−5.8% a year beyond the market with 10 a side); NSE's open interest cannot tell who bought, which the paper needed. Frog in the pan earned 8.7% a year with 10 a side (t 1.10), and 12.2% before costs (t 1.55), not enough to qualify. Nothing was tested.

## Round 69: same-month seasonality and long-term reversal

Two older signals on round 66's long data, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round69_plan.md`](docs/round69_plan.md)). Both need three years of share returns, so the fit runs on expiries from February 2013 to December 2020, as the plan was amended to say before anything ran.

### The protocol

- **Two ideas, 4 grid points (137, 138):** same-month seasonality, the share's average return in the coming calendar month over the last 3 to 5 years (Heston and Sadka 2008), and long-term reversal, buying the biggest losers of the three years before the last one (De Bondt and Thaler 1985). Round 10's book from the close after each expiry, N = 10 or 20, beyond the market.
- **Bar:** 138 tests in all, so p below 0.05 / 138 = 0.000362.

### Results

<!-- begin:round69 -->
**137. Same-month seasonality**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 137. Same-month seasonality | 10 | 2.2% | 6.1% | 0.24 | 3 of 8 | no |
| 137. Same-month seasonality | 20 | 2.6% | 6.5% | 0.36 | 3 of 8 | no |

Fit years: monthly stock expiries February 2013 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000362.

**138. Long-term reversal**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 138. Long-term reversal | 10 | −27.9% | −24.1% | −3.48 | 1 of 8 | no |
| 138. Long-term reversal | 20 | −24.8% | −21.0% | −3.61 | 0 of 8 | no |

Fit years: monthly stock expiries February 2013 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000362.
<!-- end:round69 -->

[`results/round69/report.md`](results/round69/report.md) is written by [`scripts/round3/r69report.py`](scripts/round3/r69report.py) from the JSON files beside it.

- **Seasonality is faint and long-term reversal runs backwards.** Seasonality earned 2.2% to 2.6% a year beyond the market (t 0.36 at best). Buying the long-term losers lost 25% to 28% a year (t −3.5): in Indian stock futures from 2013 to 2020 the shares that rose most over the three years before last kept beating those that fell most. Turning the rule round after seeing that would make it a new idea fitted on years it was chosen from, so under rule 3 it could only go to a paper record. Nothing qualified, so nothing was tested.

## Round 70: futures volume shocks and open-interest growth

Two signals from how much stock futures are traded and held, on round 66's eleven years, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round70_plan.md`](docs/round70_plan.md)).

### The protocol

- **Two ideas, 4 grid points (139, 140):** a futures volume shock, the last week's futures trading against the usual (after Gervais, Kaniel and Mingelgrin 2001), and open-interest growth since the last expiry (after Hong and Yogo 2012). Round 10's book from the close after each expiry, buying the highest, N = 10 or 20, beyond the market.
- **Bar:** 140 tests in all, so p below 0.05 / 140 = 0.000357.

### Results

<!-- begin:round70 -->
**139. Futures volume shock**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 139. Futures volume shock | 10 | 8.1% | 11.9% | 1.64 | 8 of 11 | no |
| 139. Futures volume shock | 20 | −1.0% | 2.8% | −0.27 | 7 of 11 | no |

Fit years: monthly stock expiries February 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000357.

**140. Open-interest growth**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 140. Open-interest growth | 10 | −1.2% | 2.7% | −0.27 | 5 of 11 | no |
| 140. Open-interest growth | 20 | −1.1% | 2.7% | −0.35 | 5 of 11 | no |

Fit years: monthly stock expiries February 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000357.
<!-- end:round70 -->

[`results/round70/report.md`](results/round70/report.md) is written by [`scripts/round3/r70report.py`](scripts/round3/r70report.py) from the JSON files beside it.

- **Neither qualified.** The volume shock with 10 a side earned 8.1% a year beyond the market on 2010 to 2020 (t 1.64, 8 of 11 years up), and nothing with 20 a side. Open-interest growth earned nothing. Nothing was tested.

## Round 71: residual momentum and intermediate momentum

Two refinements of momentum from the literature, on round 66's long data, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round71_plan.md`](docs/round71_plan.md)). Both need a year of share returns, so the fit runs on expiries from February 2011 to December 2020.

### The protocol

- **Two ideas, 4 grid points (141, 142):** residual momentum, the past year's gains beyond what the market explains, over their own volatility (Blitz, Huij and Martens 2011), and intermediate momentum, the return from 12 to 7 months before (Novy-Marx 2012). Round 10's book from the close after each expiry, buying the highest, N = 10 or 20, beyond the market.
- **Bar:** 142 tests in all, so p below 0.05 / 142 = 0.000352.

### Results

<!-- begin:round71 -->
**141. Residual momentum**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 141. Residual momentum | 10 | 15.7% | 19.6% | 1.77 | 6 of 10 | no |
| 141. Residual momentum | 20 | 10.7% | 14.5% | 1.50 | 6 of 10 | no |

Fit years: monthly stock expiries February 2011 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000352.

**142. Intermediate momentum**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 142. Intermediate momentum | 10 | 7.4% | 11.3% | 0.80 | 4 of 10 | no |
| 142. Intermediate momentum | 20 | 5.5% | 9.4% | 0.78 | 3 of 10 | no |

Fit years: monthly stock expiries February 2011 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000352.
<!-- end:round71 -->

[`results/round71/report.md`](results/round71/report.md) is written by [`scripts/round3/r71report.py`](scripts/round3/r71report.py) from the JSON files beside it. From this round on, each fit setting's monthly returns are saved in its `fit.json`.

- **Residual momentum came close; intermediate momentum did not.** Residual momentum with 10 a side earned 15.7% a year beyond the market on 2011 to 2020 (t 1.77, 6 of 10 years up), short of the t of 2 needed. Intermediate momentum had a t of 0.80. Nothing qualified, so nothing was tested.

## Round 72: downside beta and coskewness

Two risk-based signals on round 66's long data, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round72_plan.md`](docs/round72_plan.md)).

### The protocol

- **Two ideas, 4 grid points (143, 144):** downside beta, how much a share falls with the market on its down days (Ang, Chen and Xing 2006), and negative coskewness, how little it gains when the market swings (Harvey and Siddique 2000), each over the last 252 trading days. The papers say both are rewarded risks, so the book buys the highest downside beta and the most negative coskewness. Round 10's book from the close after each expiry, N = 10 or 20, beyond the market, fitted on 2011 to 2020.
- **Bar:** 144 tests in all, so p below 0.05 / 144 = 0.000347.

### Results

<!-- begin:round72 -->
**143. Downside beta**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 143. Downside beta | 10 | −25.9% | −22.0% | −3.20 | 2 of 10 | no |
| 143. Downside beta | 20 | −24.5% | −20.6% | −4.03 | 1 of 10 | no |

Fit years: monthly stock expiries February 2011 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000347.

**144. Negative coskewness**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 144. Negative coskewness | 10 | −5.6% | −1.8% | −0.83 | 3 of 10 | no |
| 144. Negative coskewness | 20 | −4.2% | −0.3% | −0.94 | 4 of 10 | no |

Fit years: monthly stock expiries February 2011 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000347.
<!-- end:round72 -->

[`results/round72/report.md`](results/round72/report.md) is written by [`scripts/round3/r72report.py`](scripts/round3/r72report.py) from the JSON files beside it.

- **Downside risk was punished, not rewarded.** Buying the highest downside beta lost 25% to 26% a year beyond the market on 2011 to 2020 (t −3.2 and −4.0): in Indian stock futures, the shares that fell hardest with the market kept doing worse even after allowing for their beta, in line with the low-risk results of rounds 8 and 15 rather than with the paper. Coskewness had nothing (t −0.83 at best). Under rule 3, turning either rule round now would only qualify for a paper record. Nothing qualified, so nothing was tested.

## Round 73: basis momentum in stock futures

Boons and Prado (2019) found that in commodity futures, the past year's return of the nearest contract less that of the next one predicts returns. Round 73 asked the same of NSE's stock futures, on round 66's long data, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round73_plan.md`](docs/round73_plan.md)).

### The protocol

- **One idea, 2 grid points (145):** over the last 252 trading days, each day's return of the nearest stock future less that of the next one, the two contracts fixed as of the day before. Round 10's book from the close after each expiry, buying the highest, N = 10 or 20, beyond the market, fitted on 2011 to 2020.
- **Bar:** 145 tests in all, so p below 0.05 / 145 = 0.000345.
- **One departure from the plan:** the plan said the compounded near return less the compounded next return; the code adds up the daily differences instead. The two differ only by the cross terms of small daily moves.

### Results

<!-- begin:round73 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 145. Basis momentum | 10 | 4.3% | 8.2% | 0.77 | 7 of 10 | no |
| 145. Basis momentum | 20 | 4.6% | 8.5% | 1.01 | 6 of 10 | no |

Fit years: monthly stock expiries February 2011 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000345.
<!-- end:round73 -->

[`results/round73/report.md`](results/round73/report.md) is written by [`scripts/round3/r73report.py`](scripts/round3/r73report.py) from the JSON files beside it.

- **Nothing in stock futures.** Basis momentum earned 4.3% to 4.6% a year beyond the market on 2011 to 2020 (t 1.01 at best). Stock futures curves are set almost entirely by interest rates and dividends, leaving little of the hedging pressure the paper found in commodities. Nothing was tested.

## Round 74: price acceleration and return skewness

Two more signals from the shares' own past returns, on round 66's long data, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round74_plan.md`](docs/round74_plan.md)).

### The protocol

- **Two ideas, 4 grid points (146, 147):** price acceleration, the last six months' return less the six before (Gettleman and Marks 2006), and low return skewness over the last year (Boyer, Mitton and Vorkink 2010). Round 10's book from the close after each expiry, buying the highest, N = 10 or 20, beyond the market, fitted on 2011 to 2020.
- **Bar:** 147 tests in all, so p below 0.05 / 147 = 0.000340.

### Results

<!-- begin:round74 -->
**146. Price acceleration**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 146. Price acceleration | 10 | −8.8% | −5.0% | −1.29 | 1 of 10 | no |
| 146. Price acceleration | 20 | −5.5% | −1.6% | −0.96 | 4 of 10 | no |

Fit years: monthly stock expiries February 2011 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000340.

**147. Low return skewness**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 147. Low return skewness | 10 | 1.7% | 5.5% | 0.27 | 4 of 10 | no |
| 147. Low return skewness | 20 | −4.6% | −0.7% | −1.02 | 3 of 10 | no |

Fit years: monthly stock expiries February 2011 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000340.
<!-- end:round74 -->

[`results/round74/report.md`](results/round74/report.md) is written by [`scripts/round3/r74report.py`](scripts/round3/r74report.py) from the JSON files beside it.

- **Neither qualified.** Price acceleration lost money (t −1.29 with 10 a side), and low skewness had nothing (t 0.27 at best). Nothing was tested.

## Round 75: futures churn and news-day drift

Two signals from futures trading, on round 66's long data, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round75_plan.md`](docs/round75_plan.md)).

### The protocol

- **Two ideas, 4 grid points (148, 149):** low futures churn, a month's futures trading over the open interest (after Baker and Stein 2004), and news-day drift, the share's returns on days its futures traded more than twice their usual amount (after Chan 2003). Round 10's book from the close after each expiry, buying the highest, N = 10 or 20, beyond the market, fitted on 2010 to 2020.
- **Bar:** 149 tests in all, so p below 0.05 / 149 = 0.000336.

### Results

<!-- begin:round75 -->
**148. Low futures churn (units wrong, see text)**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 148. Low futures churn (units wrong, see text) | 10 | −37.1% | −33.2% | −5.80 | 0 of 11 | no |
| 148. Low futures churn (units wrong, see text) | 20 | −31.1% | −27.3% | −5.36 | 0 of 11 | no |

Fit years: monthly stock expiries February 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000336.

**149. News-day drift**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 149. News-day drift | 10 | −0.1% | 3.7% | −0.01 | 5 of 11 | no |
| 149. News-day drift | 20 | −0.4% | 3.3% | −0.11 | 5 of 11 | no |

Fit years: monthly stock expiries February 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000336.
<!-- end:round75 -->

[`results/round75/report.md`](results/round75/report.md) is written by [`scripts/round3/r75report.py`](scripts/round3/r75report.py) from the JSON files beside it.

- **The churn score measured the wrong thing.** It lost 37% a year beyond the market (t −5.8, down in all 11 years), which is too strong to be churn. In NSE's files before July 2024, futures trading is counted in contracts but open interest in shares, so the score was really the lot size, and lot sizes are largest for the cheapest shares. Its long side held low-priced shares such as Vodafone Idea, GMR and BHEL, which fell hard over 2010 to 2020. The older files give no lot size, so the score cannot be fixed for those years; idea 148 still counts, and nothing was tested.
- **News-day drift had nothing** (t −0.01). Nothing qualified.
- **Earlier rounds checked for the same mistake.** Rounds 10, 68 and 70 compare open interest with open interest, or trading with trading, so the units cancel there.

## Round 76: dear against cheap stock futures

Round 75's churn score turned out to measure share price, and on 2010 to 2020 the cheapest stock futures lost about a third a year against the dearest. That matches Birru and Wang (2016): investors overpay for low-priced shares. Round 76 made it a rule of its own and tested it once, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round76_plan.md`](docs/round76_plan.md)). It was chosen after seeing round 75's fit years, so its fit was only a formality and the test its only real evidence.

### The protocol

- **One idea, 2 grid points (150):** on each expiry day, the next-expiry future's price. Round 10's book from the close after each expiry buys the N dearest and sells the N cheapest, N = 10 or 20, beyond the market.
- **Bar:** 150 tests in all, so p below 0.05 / 150 = 0.000333, with the bootstrap and cost checks.

### Results

<!-- begin:round76 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 150. Dear against cheap | 10 | 27.0% | 30.9% | 3.43 | 10 of 11 | yes |
| 150. Dear against cheap | 20 | 24.0% | 27.9% | 3.69 | 10 of 11 | yes |

Fit years: monthly stock expiries February 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **−6.2%** | **−0.35** | **0.8578** | **2 of 6** |
| Twice the costs | −10.1% | −0.57 | 0.9579 | 1 of 6 |
| 2021 to 2023 | −12.7% | −0.65 | 0.9681 | 1 of 3 |
| 2024 on | 0.4% | 0.03 | 0.4807 | 1 of 3 |
| Long side | −1.2% | −0.12 | 0.6179 | 3 of 6 |
| Short side | −7.9% | −0.48 | 0.9219 | 1 of 6 |

The bar is p below 0.05 / 150 = 0.000333 by both Newey-West and a block bootstrap (p 0.8429), with a positive mean at 1.5 times the costs; the rule fails.
<!-- end:round76 -->

[`results/round76/report.md`](results/round76/report.md) is written by [`scripts/round3/r76report.py`](scripts/round3/r76report.py) from the JSON files beside it.

- **The strongest fit yet, and it turned round on the test.** With 20 a side the rule earned 24.0% a year beyond the market on 2010 to 2020 (t 3.69, 10 of 11 years up). On 2021 to November 2026 it lost 6.2% a year, down in 4 of 6 years, almost all of it in 2021 to 2023 (−12.7% a year), when low-priced Indian shares rallied hardest.
- **The same thing has now happened four times.** Low beta (round 16), low idiosyncratic volatility (round 65), low downside beta (round 72's backwards result) and dear shares (here) all looked strong before 2021 and lost after it. Something changed in 2021: the retail and options boom lifted exactly the cheap, volatile shares these rules sell. A rule that bets on that pattern cannot be judged on the years it reversed in, and the paper record is where the next evidence will come from.

## Round 77: timing the index from futures and options positioning

Rounds 63 to 76 ranked stock futures against each other. Round 77 moved to timing the two big index futures, Nifty and Bank Nifty, with three positioning readings that Indian F&O traders watch every day, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round77_plan.md`](docs/round77_plan.md)). No earlier round had read index open interest by day, so these were three new ideas with a real fit on 2010 to 2020.

### The protocol

- **151. Put-call ratio, 4 grid points:** total put open interest over call open interest across all expiries. Long the index future when the ratio is above its trailing median of 20 or 60 days, short when below; held 1 day or read every 5 days.
- **152. Open-interest build-up, 4 grid points:** price up with futures open interest up by more than 0% or 2%: long. Price down with open interest up: short. Open interest falling: flat. Held 1 or 5 days.
- **153. Rollover, 2 grid points:** read 1 or 3 days before each monthly expiry, the share of futures open interest already in the next month. Above its median of the last 12 expiries: take the series' direction for the next month; otherwise flat.
- **Book:** the near future, rolled at each expiry, traded at the close after each reading, with round 5's costs and a round trip at each roll. Both indexes are averaged, beyond each one's own buy-and-hold future with beta frozen at fit.
- **Bar:** 153 tests in all, so p below 0.05 / 153 = 0.000327, with the bootstrap and cost checks.

### Results

<!-- begin:round77 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 151. Put-call ratio | median of 20 days, held 1 day | 2.8% | 7.8% | 0.53 | 5 of 11 | no |
| 151. Put-call ratio | median of 20 days, held 5 days | −1.7% | 1.0% | −0.32 | 4 of 11 | no |
| 151. Put-call ratio | median of 60 days, held 1 day | 7.5% | 11.7% | 1.33 | 7 of 11 | no |
| 151. Put-call ratio | median of 60 days, held 5 days | 8.2% | 10.5% | 1.76 | 8 of 11 | no |
| 152. Open-interest build-up | change over 0%, held 1 day | −4.2% | 3.7% | −1.11 | 5 of 11 | no |
| 152. Open-interest build-up | change over 0%, held 5 days | −2.3% | −0.1% | −0.54 | 5 of 11 | no |
| 152. Open-interest build-up | change over 2%, held 1 day | −2.6% | 3.4% | −0.87 | 4 of 11 | no |
| 152. Open-interest build-up | change over 2%, held 5 days | −2.0% | −0.3% | −0.56 | 6 of 11 | no |
| 153. Rollover | read 1 day before expiry | 2.8% | 3.3% | 0.73 | 6 of 10 | no |
| 153. Rollover | read 3 days before expiry | 1.0% | 1.9% | 0.24 | 4 of 10 | no |

Fit years: February 2010 (March 2011 for the rollover) to December 2020, Nifty and Bank Nifty near futures averaged, beyond each index's own buy-and-hold future with beta fitted on these years, readings from day t's file traded at day t+1's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000327.
<!-- end:round77 -->

[`results/round77/report.md`](results/round77/report.md) is written by [`scripts/round3/r77report.py`](scripts/round3/r77report.py) from the JSON files beside it.

- **None of the three readings timed the index.** The put-call ratio came closest: long when the ratio was above its 60-day median earned 8.2% a year beyond the market after costs on 2010 to 2020, but with a t of 1.76 and 8 of 11 years up it fell short of qualifying. Build-up lost money after costs in every setting, and rollover earned under 3% a year.
- **The popular readings carry little.** Before costs, build-up held for a day made 3.7% a year, and costs took all of it. Index futures are cheap to trade, so the problem is the signal, not the costs.

## Round 78: short-term reversal in stock futures

Every stock-futures round so far held positions from one monthly expiry to the next. Round 78 tried the oldest short-horizon finding in stock returns, that last week's losers beat last week's winners over the next week or two (Jegadeesh 1990, Lehmann 1990), under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round78_plan.md`](docs/round78_plan.md)). Round 49 had tested a one-month residual reversal; no round had traded reversal over one or two weeks.

### The protocol

- **154. Weekly reversal, 4 grid points:** every L = 5 or 10 trading days, buy the N = 10 or 20 stock futures with the lowest return over the last L days and sell the N highest, from the next close for L days.
- **155. Residual weekly reversal, 4 grid points:** the same, with each day's return less the stock's beta times the Nifty future's, beta from the previous 250 days.
- **Book:** daily returns of each near future, rolled at expiry; round 10's costs on every rupee traded at a rebalance and on every rupee rolled; beyond the Nifty future with beta frozen at fit.
- **Bar:** 155 tests in all, so p below 0.05 / 155 = 0.000323, with the bootstrap and cost checks.

### Results

<!-- begin:round78 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 154. Weekly reversal | last 5 days, 10 a side | −26.5% | −9.0% | −4.31 | 0 of 11 | no |
| 154. Weekly reversal | last 5 days, 20 a side | −24.7% | −8.1% | −4.19 | 1 of 11 | no |
| 154. Weekly reversal | last 10 days, 10 a side | −27.6% | −17.0% | −4.02 | 2 of 11 | no |
| 154. Weekly reversal | last 10 days, 20 a side | −20.1% | −9.9% | −3.72 | 2 of 11 | no |
| 155. Residual weekly reversal | last 5 days, 10 a side | −24.2% | −6.9% | −3.37 | 1 of 10 | no |
| 155. Residual weekly reversal | last 5 days, 20 a side | −23.1% | −6.6% | −3.94 | 0 of 10 | no |
| 155. Residual weekly reversal | last 10 days, 10 a side | −28.2% | −17.7% | −4.08 | 1 of 10 | no |
| 155. Residual weekly reversal | last 10 days, 20 a side | −21.7% | −11.7% | −3.59 | 1 of 10 | no |

Fit years: February 2010 (February 2011 for the residual) to December 2020, long-short stock futures rebalanced every 5 or 10 trading days, beyond the Nifty future with beta fitted on these years, scores read at day t's close and traded at day t+1's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000323.
<!-- end:round78 -->

[`results/round78/report.md`](results/round78/report.md) is written by [`scripts/round3/r78report.py`](scripts/round3/r78report.py) from the JSON files beside it.

- **Indian stock futures did not reverse over a week or two; they kept going.** Before costs every setting lost, 7% to 18% a year on 2010 to 2020, so last week's winners went on beating last week's losers. After costs the losses were 20% to 28% a year, with t between −3.4 and −4.3.
- **The opposite rule would not have saved it.** Trading every week or two cost about 10% to 18% a year. The momentum side of the same book made at most 17.7% a year before costs, so after costs it would have kept almost nothing. Nothing qualified, so nothing was tested.

## Round 79: timing the Nifty from who holds index futures

Every evening NSE publishes how many index futures each kind of participant holds long and short: clients (mostly retail), domestic institutions, foreign institutions (FIIs) and proprietary desks. Indian market commentary reads FIIs' positioning as "smart money" and clients' as a sign to fade. Round 79 timed the Nifty future with these files for the first time, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round79_plan.md`](docs/round79_plan.md)).

### The protocol

- **156. FII long share, 4 grid points:** FIIs' index futures longs over longs plus shorts. Long the Nifty future when the share is above its trailing median of 20 or 60 days, short when below; held 1 day or read every 5 days.
- **157. FII long share change, 2 grid points:** long when the share rose over the last 1 or 5 days, short when it fell.
- **158. Clients read the other way, 4 grid points:** short when clients' long share is above its trailing median, long when below.
- **Book:** round 77's Nifty near future, traded at the close after each file, beyond its buy-and-hold future with beta frozen at fit. Shares are ratios of contracts, so lot-size changes do not move them.
- **Bar:** 158 tests in all, so p below 0.05 / 158 = 0.000316, with the bootstrap and cost checks.

### Results

<!-- begin:round79 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 156. FII long share | median of 20 days, held 1 day | −8.9% | −5.5% | −2.42 | 1 of 9 | no |
| 156. FII long share | median of 20 days, held 5 days | −11.9% | −9.6% | −1.92 | 2 of 9 | no |
| 156. FII long share | median of 60 days, held 1 day | 2.9% | 5.5% | 0.63 | 4 of 9 | no |
| 156. FII long share | median of 60 days, held 5 days | 9.5% | 11.2% | 1.70 | 6 of 9 | no |
| 157. FII long share change | change over 1 day | −3.9% | 5.7% | −0.63 | 2 of 9 | no |
| 157. FII long share change | change over 5 days | 0.3% | 3.2% | 0.05 | 6 of 9 | no |
| 158. Clients read the other way | median of 20 days, held 1 day | −13.6% | −10.3% | −3.78 | 1 of 9 | no |
| 158. Clients read the other way | median of 20 days, held 5 days | −15.8% | −13.7% | −3.21 | 1 of 9 | no |
| 158. Clients read the other way | median of 60 days, held 1 day | −2.3% | 0.2% | −0.38 | 3 of 9 | no |
| 158. Clients read the other way | median of 60 days, held 5 days | 3.7% | 5.4% | 0.65 | 4 of 9 | no |

Fit years: April 2012 to December 2020, the Nifty near future, beyond its buy-and-hold future with beta fitted on these years, readings from day t's participant file traded at day t+1's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000316.
<!-- end:round79 -->

[`results/round79/report.md`](results/round79/report.md) is written by [`scripts/round3/r79report.py`](scripts/round3/r79report.py) from the JSON files beside it. The 3,668 daily files' md5s are in [`results/round79/source_md5.json`](results/round79/source_md5.json).

- **The popular readings were backwards over short spans.** Over a 20-day median, fading clients lost 13.6% a year after costs on 2012 to 2020 (t −3.78), and following FIIs lost 8.9% a year (t −2.42). The two are close to one finding, because clients and FIIs often take the other side of each other's index futures. When clients' long share rose above its recent level, the Nifty tended to do well over the next days.
- **Over 60 days the signs flip, but weakly.** Following FIIs against a 60-day median earned 9.5% a year (t 1.70), short of qualifying. Nothing qualified, so nothing was tested. Following clients over 20 days was chosen from these fit years, so it can only be tested as a new idea, with its fit as a formality.

## Round 80: following clients' index futures positioning

Round 79 found that fading clients' index futures positioning over a 20-day median lost 13.6% a year on 2012 to 2020, so the opposite rule did well on those years. Round 80 made following clients a rule of its own and tested it once, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round80_plan.md`](docs/round80_plan.md)). It was chosen after seeing round 79's fit years, so its fit was only a formality and the test its only real evidence.

### The protocol

- **One idea, 2 grid points (159):** long the Nifty near future when clients' long share of index futures is above its median of the previous 20 days, short when below; held 1 day or read every 5 days. Round 79's book, unchanged.
- **Bar:** 159 tests in all, so p below 0.05 / 159 = 0.000314, with the bootstrap and cost checks.

### Results

<!-- begin:round80 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 159. Following clients | median of 20 days, held 1 day | 6.9% | 10.2% | 1.95 | 6 of 9 | no |
| 159. Following clients | median of 20 days, held 5 days | 11.6% | 13.7% | 2.40 | 8 of 9 | yes |

Fit years: April 2012 to December 2020, the Nifty near future, beyond its buy-and-hold future with beta fitted on these years, readings from day t's participant file traded at day t+1's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Chosen from round 79's fit years, so this fit is only a formality.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Bootstrap p | Years up | Passes? |
|---|---:|---:|---:|---:|---:|:---:|
| 159. Following clients | −7.0% | −0.54 | 0.9184 | 0.9016 | 2 of 6 | no |

The bar is p below 0.05 / 159 = 0.000314 by both Newey-West and the bootstrap.
<!-- end:round80 -->

[`results/round80/report.md`](results/round80/report.md) is written by [`scripts/round3/r80report.py`](scripts/round3/r80report.py) from the JSON files beside it.

- **It turned round on the test, like every rule chosen from fit years so far.** Read every 5 days, following clients earned 11.6% a year beyond the market on 2012 to 2020 (t 2.40, 8 of 9 years up). On 2021 to November 2026 it lost 7.0% a year, down in 4 of 6 years: −8.8% a year in 2021 to 2023 and −5.2% from 2024.
- **What a pattern found in the data is worth.** Rounds 39, 42, 44, 76 and now 80 were each chosen after an earlier round's result, and none passed. A strong t on the years an idea was found in says little about the years after.

## Round 81: what option trading says about the share

Two US findings say informed traders show up in option trading before the share moves: shares whose options trade heavily against the share earn less (Johnson and So 2012), and so do shares with heavy put trading against call trading (Pan and Poteshman 2006). Round 81 tried both on Indian stock futures from 2010, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round81_plan.md`](docs/round81_plan.md)). Earlier rounds used option open interest on expiry day; none had used option trading.

### The protocol

- **160. Option to share trading, 2 grid points:** over the 20 F&O file days up to each monthly expiry, the notional rupees of the stock's options traded over the rupees of its shares traded. Round 10's book buys the N = 10 or 20 lowest and sells the highest, beyond the market.
- **161. Put to call trading, 2 grid points:** over the same days, the rupees of puts traded over calls; the lowest are bought.
- **Data:** NSE reports option turnover as notional rupees in both its old and its 2024 file formats, so the ratios mean the same thing throughout.
- **Bar:** 161 tests in all, so p below 0.05 / 161 = 0.000311, with the bootstrap and cost checks.

### Results

<!-- begin:round81 -->
**160. Option to share trading**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 160. Option to share trading | 10 | 2.5% | 6.0% | 0.49 | 8 of 11 | no |
| 160. Option to share trading | 20 | 3.7% | 7.2% | 1.11 | 8 of 11 | no |

Fit years: monthly stock expiries February 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000311.

**161. Put to call trading**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 161. Put to call trading | 10 | −6.8% | −3.3% | −1.20 | 4 of 11 | no |
| 161. Put to call trading | 20 | −8.5% | −4.9% | −2.05 | 3 of 11 | no |

Fit years: monthly stock expiries February 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000311.
<!-- end:round81 -->

[`results/round81/report.md`](results/round81/report.md) is written by [`scripts/round3/r81report.py`](scripts/round3/r81report.py) from the JSON files beside it.

- **Option trading carried little about Indian shares.** Buying the stocks with the least option trading against share trading earned 3.7% a year beyond the market on 2010 to 2020 with 20 a side, a t of 1.11.
- **Heavy put trading was a good sign, not a bad one.** Buying the lowest put-to-call trading lost 8.5% a year with 20 a side (t −2.05). About 68% of the notional traded in Indian stock options from 2010 to 2026 was in calls, and heavy put trading may more often be hedging or put selling than informed selling. Nothing qualified, so nothing was tested.

## Round 82: slow-reacting shares and erratic trading

Round 82 tried two US findings about how a share trades, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round82_plan.md`](docs/round82_plan.md)). Shares whose prices take longest to reflect market news earn more (Hou and Moskowitz 2005), and shares whose trading varies most from day to day earn less (Chordia, Subrahmanyam and Anshuman 2001). No round had used either measure.

### The protocol

- **162. Price delay, 2 grid points:** over the previous 250 F&O days, 1 minus the R² of the stock future's daily return on the Nifty future's that day, over the R² with the 4 previous days' added. Round 10's book buys the N = 10 or 20 highest and sells the lowest, beyond the market.
- **163. Steady trading, 2 grid points:** over the previous 250 share-file days, the standard deviation of the share's daily rupees traded over their mean. The steadiest are bought and the most erratic sold.
- **Bar:** 163 tests in all, so p below 0.05 / 163 = 0.000307, with the bootstrap and cost checks.

### Results

<!-- begin:round82 -->
**162. Price delay**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 162. Price delay | 10 | 0.2% | 4.1% | 0.03 | 5 of 10 | no |
| 162. Price delay | 20 | 3.1% | 6.9% | 0.59 | 5 of 10 | no |

Fit years: monthly stock expiries February 2011 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000307.

**163. Steady trading**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 163. Steady trading | 10 | 4.8% | 8.7% | 0.98 | 6 of 10 | no |
| 163. Steady trading | 20 | 1.0% | 4.9% | 0.27 | 4 of 10 | no |

Fit years: monthly stock expiries February 2011 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000307.
<!-- end:round82 -->

[`results/round82/report.md`](results/round82/report.md) is written by [`scripts/round3/r82report.py`](scripts/round3/r82report.py) from the JSON files beside it.

- **Neither measure sorted Indian stock futures.** The best setting, steady trading with 10 a side, earned 4.8% a year beyond the market on 2011 to 2020 with a t of 0.98; price delay earned at most 3.1% (t 0.59). F&O shares are among India's most traded, which likely leaves few of them slow to react to the market. Nothing qualified, so nothing was tested.

## Round 83: shares new to the F&O segment

SEBI and NSE add shares to the futures and options segment a few times a year, usually after they have grown and become heavily traded. US studies of option listings find shares tend to have run up before their options list and do worse afterwards. Round 83 planned to sell newly listed stock futures for their first months, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round83_plan.md`](docs/round83_plan.md)). No round had studied F&O entry.

### The protocol

- **One idea, 2 grid points (164):** at each monthly expiry, sell in equal rupees the stock futures whose first F&O file day fell in the previous 3 or 6 months, from the next close to the next expiry, beyond the market; flat with fewer than 3.
- **Data check:** at least 90% of fit periods needed 3 or more entrants for the 6-month window.
- **Bar:** 164 tests in all, so p below 0.05 / 164 = 0.000305.

### Results

<!-- begin:round83 -->
| Window | Fit periods | Median new entrants | Periods with 3 or more | Enough? |
|---|---:|---:|---:|:---:|
| 3 months | 124 | 1 | 34% | no |
| 6 months | 124 | 4 | 63% | no |

Data check on the fit periods, July 2010 to December 2020: 287 symbols got their first stock future from March 2010 on. The plan needed 3 or more entrants in at least 90% of periods for the 6-month window, so nothing was fitted or tested; the bar would have been p below 0.000305.
<!-- end:round83 -->

[`results/round83/report.md`](results/round83/report.md) is written by [`scripts/round3/r83report.py`](scripts/round3/r83report.py) from the JSON file beside it.

- **Too few shares join the F&O segment to hold a book every month.** New listings come in batches a few times a year, so in 37% of the fit periods the last 6 months had fewer than 3 entrants. The data check failed and the round stopped before any returns were looked at. The idea still counts as a test, so N went up by one.

## Round 84: timing the Nifty with the variance risk premium

Bollerslev, Tauchen and Zhou (2009) found that the gap between implied and realised variance predicts US market returns: when investors pay a lot for protection, later returns are high. Round 5 timed the Nifty on India VIX alone; round 84 used the gap, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round84_plan.md`](docs/round84_plan.md)).

### The protocol

- **One idea, 2 grid points (165):** VRP = (India VIX / 100)² less 252 times the Nifty's mean squared daily log return over 20 days. Long the Nifty near future when VRP is above its median of the previous 250 days, short below; read every 5 or 20 days and traded at the next close.
- **Book:** round 77's Nifty near future, beyond its buy-and-hold future with beta frozen at fit.
- **Bar:** 165 tests in all, so p below 0.05 / 165 = 0.000303, with the bootstrap and cost checks.

### Results

<!-- begin:round84 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 165. Variance risk premium | read every 5 days | 1.0% | 2.9% | 0.20 | 6 of 11 | no |
| 165. Variance risk premium | read every 20 days | −0.7% | 0.6% | −0.17 | 6 of 11 | no |

Fit years: February 2010 to December 2020, the Nifty near future, beyond its buy-and-hold future with beta fitted on these years, readings at day t's close traded at day t+1's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000303.
<!-- end:round84 -->

[`results/round84/report.md`](results/round84/report.md) is written by [`scripts/round3/r84report.py`](scripts/round3/r84report.py) from the JSON files beside it.

- **The variance risk premium did not time the Nifty.** Before costs the better setting made 2.9% a year beyond the market on 2010 to 2020; after costs 1.0%, with a t of 0.20. Nothing qualified, so nothing was tested.

## Round 85: timing the Nifty with its option smile

When index puts are dear or near-month options are dearer than next month's, investors are paying for protection, and the fear-premium argument (Kelly, Pastor and Veronesi 2016; Bollerslev and Todorov 2011) says later returns should be higher. Round 85 timed the Nifty with its own option smile for the first time, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round85_plan.md`](docs/round85_plan.md)).

### The protocol

- **Readings from each day's F&O file:** Nifty monthly options that traded that day, Black-76 implied volatility on the close, forward from the matching future. The front month is the nearest monthly expiry at least 7 days away.
- **166. Put skew, 2 grid points:** front-month put implied volatility near 95% of the forward less at-the-money.
- **167. Inverted term structure, 2 grid points:** front-month at-the-money implied volatility less the next month's.
- **Position:** long the Nifty near future when the reading is above its 250-day median, short below; read every 5 or 20 days and traded at the next close; beyond the buy-and-hold future with beta frozen at fit.
- **Bar:** 167 tests in all, so p below 0.05 / 167 = 0.000299, with the bootstrap and cost checks.

### Results

<!-- begin:round85 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 166. Put skew | read every 5 days | −8.2% | −5.6% | −1.69 | 3 of 10 | no |
| 166. Put skew | read every 20 days | 5.1% | 6.4% | 0.91 | 5 of 10 | no |
| 167. Inverted term structure | read every 5 days | −4.7% | −2.6% | −1.03 | 5 of 10 | no |
| 167. Inverted term structure | read every 20 days | −6.3% | −4.9% | −1.19 | 4 of 10 | no |

Fit years: February 2011 to December 2020, the Nifty near future, beyond its buy-and-hold future with beta fitted on these years, readings at day t's close traded at day t+1's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000299.
<!-- end:round85 -->

[`results/round85/report.md`](results/round85/report.md) is written by [`scripts/round3/r85report.py`](scripts/round3/r85report.py) from the JSON files beside it.

- **The Nifty's smile did not time the Nifty.** The best setting, put skew read monthly, earned 5.1% a year beyond the market on 2011 to 2020 with a t of 0.91. Read weekly, the same reading lost 8.2% a year, and an inverted term structure lost money in both settings. Nothing qualified, so nothing was tested.

## Round 86: oil and the dollar as leading signs for the Nifty

Rises in the oil price have been found to predict lower stock returns over the following month in many countries (Driesprong, Jacobsen and Maat 2008), and India imports most of its oil. A stronger US dollar is also read as bad news for emerging markets, with foreign investors' flows following it. Round 86 timed the Nifty with both for the first time, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round86_plan.md`](docs/round86_plan.md)).

### The protocol

- **168. Oil, 2 grid points:** Brent crude's change over its last 20 closes dated before the Indian day. Short the Nifty near future after a rise, long after a fall; read every 5 or 20 days and traded at the next close.
- **169. The dollar, 2 grid points:** the same with the US dollar index.
- **Data:** Yahoo's daily closes for `BZ=F` and `DX-Y.NYB`; US markets close after India's, so only earlier closes are used.
- **Bar:** 169 tests in all, so p below 0.05 / 169 = 0.000296, with the bootstrap and cost checks.

### Results

<!-- begin:round86 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 168. Oil | read every 5 days | −7.1% | −5.3% | −1.25 | 4 of 11 | no |
| 168. Oil | read every 20 days | −9.5% | −8.1% | −1.72 | 3 of 11 | no |
| 169. The dollar | read every 5 days | −10.3% | −8.5% | −2.69 | 3 of 11 | no |
| 169. The dollar | read every 20 days | 2.4% | 3.8% | 0.50 | 6 of 11 | no |

Fit years: February 2010 to December 2020, the Nifty near future, beyond its buy-and-hold future with beta fitted on these years, readings from US closes before day t traded at day t+1's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000296.
<!-- end:round86 -->

[`results/round86/report.md`](results/round86/report.md) is written by [`scripts/round3/r86report.py`](scripts/round3/r86report.py) from the JSON files beside it. The two price files' md5s are in [`results/round86/source_md5.json`](results/round86/source_md5.json).

- **Both readings were mostly backwards on 2010 to 2020.** Selling the Nifty after oil rose lost 7.1% to 9.5% a year beyond the market, and selling it after the dollar rose, read weekly, lost 10.3% a year (t −2.69). Over these years the Nifty tended to do better, not worse, in the weeks after oil and the dollar rose. Only the dollar read monthly made money, 2.4% a year with a t of 0.50. Nothing qualified, so nothing was tested.

## Round 87: rollover and build-up in each stock future

Indian F&O desks read two things in every stock future near expiry: how much of the open interest has been rolled into next month, and whether open interest grew with the price ("long build-up") or against it ("short build-up"). Round 77 tested both on the index; round 87 ranked stock futures on them, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round87_plan.md`](docs/round87_plan.md)).

### The protocol

- **170. Signed rollover, 2 grid points:** on the day before each monthly expiry, the share of the stock's futures open interest in next month's contract, times the sign of the month's price change. Round 10's book buys the N = 10 or 20 highest and sells the lowest, beyond the market.
- **171. Signed build-up, 2 grid points:** over the expiry month, the growth in total futures open interest where positive, times the sign of the price change. Long build-up is bought and short build-up sold.
- **Bar:** 171 tests in all, so p below 0.05 / 171 = 0.000292, with the bootstrap and cost checks.

### Results

<!-- begin:round87 -->
**170. Signed rollover**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 170. Signed rollover | 10 | −9.0% | −5.1% | −2.01 | 2 of 11 | no |
| 170. Signed rollover | 20 | −4.9% | −1.0% | −1.58 | 3 of 11 | no |

Fit years: monthly stock expiries March 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000292.

**171. Signed build-up**

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 171. Signed build-up | 10 | 6.6% | 10.5% | 1.33 | 7 of 11 | no |
| 171. Signed build-up | 20 | 6.1% | 10.0% | 1.56 | 8 of 11 | no |

Fit years: monthly stock expiries March 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000292.
<!-- end:round87 -->

[`results/round87/report.md`](results/round87/report.md) is written by [`scripts/round3/r87report.py`](scripts/round3/r87report.py) from the JSON files beside it.

- **Build-up came closest, short of qualifying.** Buying long build-up and selling short build-up earned 6.1% a year beyond the market on 2010 to 2020 with 20 a side, a t of 1.56 and 8 of 11 years up.
- **Signed rollover was backwards.** Heavy rollover after a rise did worse than heavy rollover after a fall, losing 9.0% a year with 10 a side (t −2.01). Nothing qualified, so nothing was tested.

## Round 88: a learned combination of the stock-futures scores

Gu, Kelly and Xiu (2020) found that a model combining many stock characteristics, retrained on past data only, predicts returns better than any one of them. Rounds 64 to 87 built 28 stock-futures scores and judged each alone. Round 88 let a model learn from all of them at once, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round88_plan.md`](docs/round88_plan.md)). Every score entered, whatever its own fit said, and the model only ever saw returns from before the month it predicted.

### The protocol

- **One idea, 4 grid points (172):** at each monthly expiry, the 28 scores are ranked across stocks. A ridge regression or gradient-boosted trees, fitted on the previous 36 periods only, predicts the next period's return rank. Round 10's book buys the N = 10 or 20 highest predictions and sells the lowest, beyond the market.
- **Walk-forward:** the model is refitted every month, in the fit years and the test alike, so nothing later is ever used.
- **Bar:** 172 tests in all, so p below 0.05 / 172 = 0.000291, with the bootstrap and cost checks.

### Results

<!-- begin:round88 -->
| Idea | Model | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|---:|:---:|
| 172. Learned combination | ridge regression | 10 | 12.5% | 16.3% | 1.11 | 3 of 7 | no |
| 172. Learned combination | ridge regression | 20 | 7.5% | 11.3% | 0.76 | 3 of 7 | no |
| 172. Learned combination | boosted trees | 10 | 15.6% | 19.4% | 1.34 | 3 of 7 | no |
| 172. Learned combination | boosted trees | 20 | 12.7% | 16.5% | 1.29 | 3 of 7 | no |

Fit years: monthly stock expiries February 2014 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000291.
<!-- end:round88 -->

[`results/round88/report.md`](results/round88/report.md) is written by [`scripts/round3/r88report.py`](scripts/round3/r88report.py) from the JSON files beside it.

- **Large returns, too uneven to trust.** The trees with 10 a side earned 15.6% a year beyond the market on 2014 to 2020, more than any single score's fit in rounds 81 to 87. But the book was up in only 3 of 7 years, and 2019 alone added about 74%, so the t was 1.34. Ridge regression did less well.
- **Nothing qualified, so nothing was tested.** A model that learns from many weak scores still has to show steady gains on years it has not seen, and on the fit years it did not.

## Round 89: last fortnight's winners, held for a month

Round 78 found that last week's and fortnight's winners among stock futures kept winning before costs on 2010 to 2020, but trading every week or two cost about as much as they made. Round 89 kept the fortnight's reading and traded it only once a month, in round 10's book, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round89_plan.md`](docs/round89_plan.md)). It was chosen after seeing round 78's fit years, so its fit was only a formality.

### The protocol

- **One idea, 2 grid points (173):** at each monthly expiry, the stock future's return over the last 10 F&O days. Round 10's book buys the N = 10 or 20 highest and sells the lowest, held to the next expiry, beyond the market.
- **Bar:** 173 tests in all, so p below 0.05 / 173 = 0.000289, with the bootstrap and cost checks.

### Results

<!-- begin:round89 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 173. Last fortnight's winners | 10 | 1.5% | 5.4% | 0.21 | 6 of 11 | no |
| 173. Last fortnight's winners | 20 | 2.8% | 6.7% | 0.47 | 6 of 11 | no |

Fit years: monthly stock expiries February 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000289.
<!-- end:round89 -->

[`results/round89/report.md`](results/round89/report.md) is written by [`scripts/round3/r89report.py`](scripts/round3/r89report.py) from the JSON files beside it.

- **The fortnight's head start faded within a month.** Held from one expiry to the next, the winners beat the losers by only 5.4% to 6.7% a year before costs and 1.5% to 2.8% after, with t below 0.5. Round 78's continuation lasted days, not a month. Nothing qualified even as a formality, so nothing was tested.

## Round 90: the index futures' premium as a crowding sign

An index future trades above the index by about the interest cost to expiry, less dividends. When the premium is richer than usual, buyers are paying up for leveraged longs, which Indian commentary reads as crowding that tends to unwind. Round 90 timed Nifty and Bank Nifty futures on their own premium, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round90_plan.md`](docs/round90_plan.md)).

### The protocol

- **One idea, 2 grid points (174):** each day, the near future's close over the index close, less 1, annualised by the days to expiry (next month's future within 5 days of expiry). Short the future when the premium is above its 250-day median, long below; read every 5 or 20 days and traded at the next close.
- **Book:** round 77's, each index beyond its own buy-and-hold future with beta frozen at fit, the two averaged.
- **Bar:** 174 tests in all, so p below 0.05 / 174 = 0.000287, with the bootstrap and cost checks.

### Results

<!-- begin:round90 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 174. Fading a rich futures premium | read every 5 days | 4.2% | 6.5% | 0.94 | 7 of 10 | no |
| 174. Fading a rich futures premium | read every 20 days | 2.9% | 4.3% | 0.57 | 5 of 10 | no |

Fit years: February 2011 to December 2020, Nifty and Bank Nifty near futures averaged, each beyond its buy-and-hold future with beta fitted on these years, readings at day t's close traded at day t+1's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000287.
<!-- end:round90 -->

[`results/round90/report.md`](results/round90/report.md) is written by [`scripts/round3/r90report.py`](scripts/round3/r90report.py) from the JSON files beside it.

- **A rich premium was a mild sign at most.** Read weekly, fading it earned 4.2% a year beyond the market on 2011 to 2020, up in 7 of 10 years but with a t of 0.94. The median premium was about 5% a year for both indexes. Nothing qualified, so nothing was tested.

## Round 91: timing the Nifty with how closely its stocks move together

Pollet and Wilson (2010) found that when stocks move together more closely than usual, the market's later returns are higher, as pay for the higher aggregate risk. Round 91 timed the Nifty with the average correlation of its F&O stocks, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round91_plan.md`](docs/round91_plan.md)). No round had used correlation across stocks.

### The protocol

- **One idea, 2 grid points (175):** each day, the average pairwise correlation of the stock futures' daily returns over the previous 60 days, from the variance of their equal-weighted average. Long the Nifty near future when it is above its 250-day median, short below; read every 5 or 20 days and traded at the next close.
- **Book:** round 77's Nifty near future, beyond its buy-and-hold future with beta frozen at fit.
- **Bar:** 175 tests in all, so p below 0.05 / 175 = 0.000286, with the bootstrap and cost checks.

### Results

<!-- begin:round91 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 175. Average correlation | read every 5 days | −0.8% | 0.5% | −0.18 | 4 of 10 | no |
| 175. Average correlation | read every 20 days | 5.6% | 6.8% | 0.92 | 7 of 10 | no |

Fit years: March 2011 to December 2020, the Nifty near future, beyond its buy-and-hold future with beta fitted on these years, readings at day t's close traded at day t+1's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000286.
<!-- end:round91 -->

[`results/round91/report.md`](results/round91/report.md) is written by [`scripts/round3/r91report.py`](scripts/round3/r91report.py) from the JSON files beside it.

- **Correlation pointed the right way, too weakly to count.** Read monthly, being long when stocks moved together earned 5.6% a year beyond the market on 2011 to 2020, up in 7 of 10 years, with a t of 0.92. Read weekly it earned nothing. The median correlation was 0.33. Nothing qualified, so nothing was tested.

## Round 92: futures open interest against share trading

Hong, Li, Ni, Scheinkman and Yan (2016) found that short interest over daily share trading, the days it would take short sellers to cover, predicts low US returns. India has no daily short-interest series, but stock futures open interest is where most leveraged bets on a share sit. Round 92 ranked stock futures on open interest against share trading, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round92_plan.md`](docs/round92_plan.md)).

### The protocol

- **One idea, 2 grid points (176):** at each monthly expiry, the rupee value of the stock's futures open interest over its share's average daily rupees traded over 20 days. Round 10's book buys the N = 10 or 20 lowest and sells the highest, beyond the market.
- **Bar:** 176 tests in all, so p below 0.05 / 176 = 0.000284, with the bootstrap and cost checks.

### Results

<!-- begin:round92 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 176. Light open interest | 10 | −3.0% | 0.9% | −0.52 | 5 of 11 | no |
| 176. Light open interest | 20 | −3.3% | 0.6% | −0.85 | 3 of 11 | no |

Fit years: monthly stock expiries February 2010 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000284.
<!-- end:round92 -->

[`results/round92/report.md`](results/round92/report.md) is written by [`scripts/round3/r92report.py`](scripts/round3/r92report.py) from the JSON files beside it.

- **Heavy open interest was not a sign of trouble.** Before costs the book made under 1% a year on 2010 to 2020, and after costs it lost about 3% a year. Futures open interest in India holds both sides' bets, so unlike short interest it does not measure pessimism. Nothing qualified, so nothing was tested.

## Round 93: following foreign investors' monthly flows

Foreign portfolio investors are the largest active buyers and sellers of Indian shares, and studies of emerging markets find their flows persist from month to month and push prices the same way. NSDL publishes their net investment each month from custodians' reports to SEBI. Round 93 timed the Nifty with it for the first time, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round93_plan.md`](docs/round93_plan.md)).

### The protocol

- **One idea, 2 grid points (177):** each month's net equity flow, read on the third F&O day of the next month, when the month is complete. Long the Nifty near future until the next reading if the flow was above zero, or above the median of the previous 12 months; short otherwise.
- **Data:** NSDL's yearly report pages from `www.fpi.nsdl.co.in`, 2009 on; their md5s are saved and the pages kept out of the repo.
- **Bar:** 177 tests in all, so p below 0.05 / 177 = 0.000282, with the bootstrap and cost checks.

### Results

<!-- begin:round93 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 177. Following foreign flows | long after net buying | −9.1% | −7.8% | −1.99 | 3 of 11 | no |
| 177. Following foreign flows | long above the 12-month median | 2.3% | 3.6% | 0.47 | 6 of 11 | no |

Fit years: February 2010 to December 2020, the Nifty near future, beyond its buy-and-hold future with beta fitted on these years, each month's flow read on the third F&O day of the next month and traded at the next close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000282.
<!-- end:round93 -->

[`results/round93/report.md`](results/round93/report.md) is written by [`scripts/round3/r93report.py`](scripts/round3/r93report.py) from the JSON files beside it.

- **Following foreign money was backwards.** Being long after a month of net foreign buying lost 9.1% a year beyond the market on 2010 to 2020 (t −1.99), up in only 3 of 11 years. By the time a month's total is known, the push from those flows seems to have run its course. Against the 12-month median the rule earned 2.3% a year, t 0.47. Nothing qualified, so nothing was tested.

## Round 94: timing the Nifty with the world's news about India

Pessimistic news has been found to predict lower market returns over the next days (Tetlock 2007), and geopolitical risk weighs on emerging markets. The GDELT Project codes millions of news reports a day into events, with who did what to whom and how negative the coverage was. Round 94 timed the Nifty with GDELT's daily record of events involving India, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round94_plan.md`](docs/round94_plan.md)). No round had used news. News data: the GDELT Project, https://www.gdeltproject.org/.

### The protocol

- **Data:** GDELT 1.0's daily event files from April 2013, keeping events whose first or second actor is Indian; only daily totals are kept, out of the repo. Each F&O day reads the file of the calendar day before, which appears after India's close, and trades at the next close.
- **178. News tone, 2 grid points:** the article-weighted average tone of those events. Long the Nifty near future when it is above its 250-day median, short below; read daily or every 5 days.
- **179. Conflict, 2 grid points:** the share of those articles about events coded as material conflict. Short when above its 250-day median, long below.
- **Bar:** 179 tests in all, so p below 0.05 / 179 = 0.000279, with the bootstrap and cost checks.

### Results

<!-- begin:round94 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 178. News tone | read daily | −4.5% | 2.0% | −0.85 | 2 of 7 | no |
| 178. News tone | read every 5 days | −3.0% | −0.6% | −0.40 | 3 of 7 | no |
| 179. Conflict | read daily | −9.5% | −1.6% | −1.77 | 1 of 7 | no |
| 179. Conflict | read every 5 days | −1.0% | 1.9% | −0.24 | 3 of 7 | no |

Fit years: April 2014 to December 2020, the Nifty near future, beyond its buy-and-hold future with beta fitted on these years, each F&O day reading the previous calendar day's GDELT file and trading at the next close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. News data: the GDELT Project, https://www.gdeltproject.org/. Nothing qualified, so nothing was tested; the bar would have been p below 0.000279.
<!-- end:round94 -->

[`results/round94/report.md`](results/round94/report.md) is written by [`scripts/round3/r94report.py`](scripts/round3/r94report.py) from the JSON files beside it.

- **The world's news about India did not time the Nifty.** Before costs no setting made more than 2.0% a year beyond the market on 2014 to 2020, and after costs every setting lost money. The median day's coverage had a tone of −2.2, with 15% of articles about conflict. Nothing qualified, so nothing was tested.

## Round 95: timing the Nifty with US Treasury yields

Rising US Treasury yields pull money out of emerging markets, and Indian shares fell hard in the 2013 "taper tantrum". Round 95 timed the Nifty with the US 10-year yield, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round95_plan.md`](docs/round95_plan.md)): short the Nifty near future after the yield rose over its last 20 closes dated before the Indian day, long after it fell, read every 5 or 20 days and traded at the next close.

<!-- begin:round95 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 180. US 10-year yield | read every 5 days | −0.9% | 1.0% | −0.17 | 7 of 11 | no |
| 180. US 10-year yield | read every 20 days | −2.3% | −0.8% | −0.43 | 5 of 11 | no |

Fit years: February 2010 to December 2020, the Nifty near future, beyond its buy-and-hold future with beta fitted on these years, readings from US closes before day t traded at day t+1's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000278.
<!-- end:round95 -->

- **US yields did not time the Nifty.** Before costs the 5-day setting made 1.0% a year beyond the market on 2010 to 2020 and the 20-day setting lost 0.8%; after costs both lost money. Nothing qualified, so nothing was tested.

## Round 96: attention on Wikipedia

How many people look a company up measures investor attention. Da, Engelberg and Gao (2011) found that jumps in Google searches for a stock are followed by higher returns for a few weeks, then a reversal; Merton's (1987) investor recognition idea says little-known shares must pay more. Round 96 tested both on Indian F&O shares, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round96_plan.md`](docs/round96_plan.md)), with round 10's monthly long-short stock-futures book. Attention is the daily page views of each company's English Wikipedia article, desktop and mobile together, summed over its earlier names and main redirects ([`results/round96/title_map.json`](results/round96/title_map.json)), from Wikimedia's page-view dumps as copied in Google BigQuery. Only whole UTC days before the expiry day are used, and trades are at the next close. About 83% of F&O shares in the fit years have an article.

<!-- begin:round96 -->
| Idea | Buy | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|---:|:---:|
| 181. Attention shock | high | 10 | −9.2% | −5.3% | −1.35 | 1 of 5 | no |
| 181. Attention shock | high | 20 | −13.7% | −9.8% | −2.18 | 1 of 5 | no |
| 181. Attention shock | low | 10 | 1.4% | 5.3% | 0.21 | 2 of 5 | no |
| 181. Attention shock | low | 20 | 6.2% | 10.0% | 0.97 | 3 of 5 | no |

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 182. Neglected shares | 10 | 0.5% | 4.4% | 0.09 | 3 of 5 | no |
| 182. Neglected shares | 20 | −2.7% | 1.2% | −0.53 | 2 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000275.
<!-- end:round96 -->

- **Attention shocks reversed, but not enough to trade.** Buying the shares whose views had jumped most over the last week lost 13.7% a year beyond the market on 2016 to 2020 with 20 a side (t −2.18), and 9.8% before costs; buying the quietest made 6.2% after costs (t 0.97). Neglected shares made under 1% a year. Nothing qualified, so nothing was tested, and the 2021 to 2026 page views were not downloaded.

## Round 97: company news from GDELT

Tetlock, Saar-Tsechansky and Macskassy (2008) find that news tone about a firm predicts its returns, which drift as markets take the news in slowly; Fang and Peress (2009) find that shares the media ignore earn more. Round 97 tested both on Indian F&O shares, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round97_plan.md`](docs/round97_plan.md)), with round 10's monthly long-short stock-futures book. The news is GDELT's Global Knowledge Graph (data: the GDELT Project), which reads world online news and lists the organisations each article names and its tone, queried in Google BigQuery. Company names are matched after dropping punctuation and words like "limited" and "india", and names that are generic or shared with other organisations are dropped ([`results/round97/name_map.json`](results/round97/name_map.json)). Only whole UTC days before the expiry day are used, and trades are at the next close.

<!-- begin:round97 -->
| Idea | Buy | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|---:|:---:|
| 183. News tone | high | 10 | −5.3% | −1.4% | −0.89 | 1 of 5 | no |
| 183. News tone | high | 20 | −8.2% | −4.4% | −2.17 | 1 of 5 | no |
| 183. News tone | low | 10 | −2.4% | 1.4% | −0.41 | 1 of 5 | no |
| 183. News tone | low | 20 | 0.6% | 4.4% | 0.15 | 2 of 5 | no |

| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 184. Little news | 10 | 4.7% | 8.5% | 1.00 | 3 of 5 | no |
| 184. Little news | 20 | 0.4% | 4.3% | 0.09 | 3 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000272.
<!-- end:round97 -->

- **Better news did not lead to higher returns.** Buying the shares whose news tone rose most over the last 30 days lost 8.2% a year beyond the market on 2016 to 2020 with 20 a side (t −2.17), so tone, like Wikipedia attention in round 96, tended to reverse within the month rather than drift. Shares with the least news made 4.7% a year with 10 a side (t 1.00). Nothing qualified, so nothing was tested, and the 2021 to 2026 news was not downloaded.

## Round 98: fading retail enthusiasm

Rounds 28, 96 and 97 each found that buying the shares people were keenest on (by overnight moves, Wikipedia attention shocks or rising news tone) lost money on 2016 to 2020, but no single measure qualified. Round 98 averaged their percentile ranks and sold the keenest shares, buying the least keen, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round98_plan.md`](docs/round98_plan.md)), with round 10's monthly long-short stock-futures book. Its parts and their direction were chosen after their fit-year results, so the fit years flatter it; only a test could judge it.

<!-- begin:round98 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 185. Fading retail enthusiasm | 10 | 8.8% | 12.7% | 0.83 | 3 of 5 | no |
| 185. Fading retail enthusiasm | 20 | 7.7% | 11.6% | 1.03 | 3 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000270.
<!-- end:round98 -->

- **Even chosen with hindsight, the combination is weak.** It made 7.7% to 8.8% a year beyond the market on 2016 to 2020 after costs, and 11.6% to 12.7% before, with Newey-West t of 0.83 and 1.03 and only 3 of 5 years up. The fade of retail enthusiasm is real in direction but too noisy to trade with round 10's costs. Nothing qualified, so nothing was tested.

## Round 99: big moves with and without news

Chan (2003) found that US shares with big monthly moves and public news keep drifting, while big moves without news reverse. Round 75 tried this with futures volume standing in for news; round 99 used GDELT's news counts, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round99_plan.md`](docs/round99_plan.md)), with round 10's monthly long-short stock-futures book: the score is a share's last-20-day move beyond the Nifty future, times +1 if it had more news than usual over the last 30 days and −1 if not.

<!-- begin:round99 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 186. Big moves with and without news | 10 | −7.9% | −4.0% | −0.95 | 2 of 5 | no |
| 186. Big moves with and without news | 20 | −4.6% | −0.7% | −0.77 | 2 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000269.
<!-- end:round99 -->

- **News did not separate drift from reversal in Indian F&O shares.** The rule lost 7.9% a year beyond the market with 10 a side and 4.6% with 20 on 2016 to 2020, and also lost before costs. Nothing qualified, so nothing was tested.

## Round 100: selling options on shares in the news

Individual investors buy options on shares that excite them, pushing option prices above what the shares later do (Lemmon and Ni 2014), and Indian retail traders buy options heavily. Round 100 sold round 12's delta-hedged at-the-money straddles on the 10 or 20 shares whose Wikipedia page views jumped most in the week before each monthly expiry (round 96's attention shock), under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round100_plan.md`](docs/round100_plan.md)), entering at the close after the expiry.

<!-- begin:round100 -->
| Idea | Straddles sold | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 187. Straddles on attention shocks | 10 | 3.8% | 13.0% | 1.40 | 3 of 5 | no |
| 187. Straddles on attention shocks | 20 | 2.9% | 11.6% | 1.02 | 3 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, round 12's delta-hedged short at-the-money straddles sold at the close after each expiry on the shares with the biggest Wikipedia attention shocks in the whole UTC days before it, with round 12's costs, beyond the market as round 12 measures it. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. Nothing qualified, so nothing was tested; the bar would have been p below 0.000267.
<!-- end:round100 -->

- **The premium is real, and costs take most of it.** Before costs the rule made 13.0% a year beyond the market with 10 straddles (t 4.47) and 11.6% with 20 (t 3.91), up in all 5 years. Round 12's costs for stock options (charges, STT and slippage on four option orders and the daily hedge) cut that to 3.8% and 2.9% (t 1.40 and 1.02). Nothing qualified, so nothing was tested. The edge would need options traded at well under round 12's assumed slippage. As a description only ([`results/round100/cost_scales.json`](results/round100/cost_scales.json)), at three quarters of round 12's costs the 10-straddle book makes 6.1% a year on 2016 to 2020 (t 2.20) and at half 8.4% (t 2.98), up in all 5 years. Round 12 assumes 2% of the premium in slippage on each option order, and NSE's daily files hold no bid or ask prices, so whether real spreads on these shares' options are that much tighter can't be checked here; this was not a test and changes no rule.

## Round 101: business-group spillovers

Cohen and Frazzini (2008) found that news about a firm's economic partners reaches its own price slowly. In India the tightest links are business groups, whose firms share owners, lenders and reputations. Round 101 scored each group member by its siblings' last-20-day return beyond the Nifty future, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round101_plan.md`](docs/round101_plan.md)), with round 10's monthly long-short stock-futures book; the 20 groups are listed in [`results/round101/groups.json`](results/round101/groups.json). Only 43 group members were scored in the median fit month, so 10 shares a side failed the data check and only 5 a side was fitted.

<!-- begin:round101 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 188. Business-group spillovers | 5 | 2.4% | 6.2% | 0.18 | 3 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000266.
<!-- end:round101 -->

- **Group news did not spread slowly.** Buying the shares whose siblings rose most made 2.4% a year beyond the market on 2016 to 2020 with 5 a side (6.2% before costs, t 0.18). Nothing qualified, so nothing was tested.

## Round 102: the slope of stock option volatility

Vasquez (2017) found that the slope of a stock's implied-volatility term structure predicts its option returns, and later work its share returns. Round 102 planned to score F&O shares on each monthly expiry day by the at-the-money implied volatility of the far month less the near month, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round102_plan.md`](docs/round102_plan.md)), with round 10's book.

<!-- begin:round102 -->
No table: the data check failed, so nothing was fitted; the bar would have been p below 0.000265.
<!-- end:round102 -->

- **The data check failed.** On expiry days the far month's stock options rarely trade: in the median fit month only 6 shares had two or more far-month options traded at all, and only 1 had both an at-the-money call and put with a close ([`results/round102/data_check.json`](results/round102/data_check.json)). Every fit month fell short of 40 scored shares, so nothing was fitted or tested.

## Round 103: high dividend yield

Dividend yield is one of the oldest value signals, and in India high-yield portfolios have been studied as a defensive tilt. Round 103 scored F&O shares on each monthly expiry day by the dividends with ex-dates in the last 365 days over the share's close, both from Yahoo, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round103_plan.md`](docs/round103_plan.md)), with round 10's book: long the highest yields, short the lowest, among shares that paid.

<!-- begin:round103 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 190. High dividend yield | 10 | −10.6% | −6.7% | −1.24 | 1 of 5 | no |
| 190. High dividend yield | 20 | −9.0% | −5.1% | −1.50 | 1 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000263.
<!-- end:round103 -->

- **High yield lost in the fit.** Both settings lost before and after costs and were up in only 1 of 5 fit years. After costs the book lost 9.0% to 10.6% a year (t −1.50 and −1.24), so a reversed sign would not have qualified either before it was chosen ([`results/round103/fit.json`](results/round103/fit.json)).

## Round 104: shares linked in the news

Scherbina and Schlusche (2015) linked US firms named in the same news stories and found that a firm's return follows its linked firms' past returns. Round 104 linked F&O shares by the GDELT articles naming both in the 12 whole months before each monthly expiry (3 or more articles), and scored each share by its linked shares' 20-day returns beyond the market, weighted by articles, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round104_plan.md`](docs/round104_plan.md)), with round 10's book.

<!-- begin:round104 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 191. Shares linked in the news | 10 | −11.6% | −7.8% | −1.54 | 0 of 5 | no |
| 191. Shares linked in the news | 20 | −6.1% | −2.2% | −1.06 | 1 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000262.
<!-- end:round104 -->

- **The linked shares' moves did not carry over.** Both settings lost before costs and neither had a positive fit year beyond one; the 10-a-side book lost in all 5 ([`results/round104/fit.json`](results/round104/fit.json)).

## Round 105: selling index straddles overnight

Muravyev and Ni (2020) found that index options lose their value mostly overnight and earn little during the day, so the seller's premium is earned from the close to the next open. Round 105 sold the nearest-expiry at-the-money Nifty or Bank Nifty straddle at each close, bought the straddle's delta in near-month futures, and closed both at the next day's open, with round 9's option charges at every side, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round105_plan.md`](docs/round105_plan.md)).

<!-- begin:round105 -->
| Idea | Index | After costs a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 192. Straddles sold overnight | Nifty | −9.7% | 3.1% | −5.05 | 0 of 5 | no |
| 192. Straddles sold overnight | Bank Nifty | −8.6% | 3.4% | −4.32 | 1 of 5 | no |

Fit years: July 2016 to December 2020, each night's profit in index points over the future's close, summed by month. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. Nothing qualified, so nothing was tested; the bar would have been p below 0.000260.
<!-- end:round105 -->

- **The premium is there overnight, and the costs are larger.** Before costs both indexes earned about 3% a year on the future's value with a Newey-West t near 1.9 and 4 of 5 fit years up, the sign the paper found ([`results/round105/gross.json`](results/round105/gross.json)). Selling and buying back two options every day at round 9's charges (1% of each premium, at least half a point, each side) costs 12% to 13% a year, so after costs the Nifty book lost in all 5 fit years and the Bank Nifty book in 4 ([`results/round105/fit.json`](results/round105/fit.json)).

## Round 106: selling index straddles over weekends

Jones and Shemesh (2018) found that US option returns are much lower over weekends and holidays than over other nights. Round 106, chosen after round 105, held round 105's delta-hedged overnight straddle only from a trading day's close to the next open when the two are 3 or more calendar days apart, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round106_plan.md`](docs/round106_plan.md)).

<!-- begin:round106 -->
| Idea | Index | After costs a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 193. Straddles sold over weekends | Nifty | −3.1% | 0.2% | −2.25 | 1 of 5 | no |
| 193. Straddles sold over weekends | Bank Nifty | −3.7% | −0.4% | −2.25 | 0 of 5 | no |

Fit years: July 2016 to December 2020, nights of 3 or more calendar days only, each night's profit in index points over the future's close, summed by month. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. Nothing qualified, so nothing was tested; the bar would have been p below 0.000259.
<!-- end:round106 -->

- **Weekends carry no premium in Indian index options.** Before costs the Nifty book earned 0.2% a year and the Bank Nifty book lost 0.4%, with t near zero ([`results/round106/gross.json`](results/round106/gross.json)), against about 3% for every night in round 105. Friday's option prices seem to allow for the weekend already, and after costs both lost ([`results/round106/fit.json`](results/round106/fit.json)).

## Round 107: uncertainty about a share's volatility

Baltussen, van Bekkum and van der Grient (2018) found that US stocks whose implied volatility moves most from day to day, for its level, earn less the next month. Round 107 measured each F&O share's at-the-money straddle volatility every trading day (nearest expiry at least 7 days away) and scored it at each monthly expiry by the standard deviation of the daily changes over the last 20 trading days, over their mean level, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round107_plan.md`](docs/round107_plan.md)), with round 10's book: long the steadiest, short the most unsteady.

<!-- begin:round107 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 194. Volatility of volatility | 10 | −0.7% | 3.1% | −0.07 | 2 of 5 | no |
| 194. Volatility of volatility | 20 | 3.2% | 7.0% | 0.46 | 3 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000258.
<!-- end:round107 -->

- **The sign is right and the effect is small.** Before costs the book made 3.1% and 7.0% a year, but the Newey-West t after costs was −0.07 and 0.46, with 2 and 3 fit years up of 5 ([`results/round107/fit.json`](results/round107/fit.json)).

## Round 108: dividend growth

Michaely, Thaler and Womack (1995) found that prices drift for a year after a firm raises or cuts its dividend. Round 108 scored F&O shares at each monthly expiry by the dividends with ex-dates in the last 365 days over those in the 365 days before (shares that paid in the earlier year only), under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round108_plan.md`](docs/round108_plan.md)), with round 10's book: long the largest increases, short the largest cuts.

<!-- begin:round108 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 195. Dividend growth | 10 | 4.6% | 8.5% | 0.59 | 3 of 5 | no |
| 195. Dividend growth | 20 | 0.4% | 4.3% | 0.09 | 3 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000256.
<!-- end:round108 -->

- **Too weak to qualify.** Before costs the book made 8.5% and 4.3% a year, but after costs the Newey-West t was 0.59 and 0.09, with 3 fit years up of 5 ([`results/round108/fit.json`](results/round108/fit.json)).

## Round 109: selling out-of-the-money stock strangles

Options away from the money are where buyers overpay most (Bondarenko 2014), and Indian retail buyers move to them when trading gets dearer (Agarwal, Ghosh, Prabhala and Zhao 2025). Round 109 took round 12's book of delta-hedged short options on the shares with the most option open interest and sold a strangle in place of the straddle: the traded call above the future nearest 105% of it and the traded put below it nearest 95%, hedged at every close with each leg's own Black-76 delta, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round109_plan.md`](docs/round109_plan.md)).

<!-- begin:round109 -->
| Idea | Shares | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 196. Stock strangles sold | 20 | 3.7% | 13.1% | 0.85 | 3 of 5 | no |
| 196. Stock strangles sold | 50 | 3.4% | 11.4% | 1.02 | 3 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 12 measures it. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000255.
<!-- end:round109 -->

- **The premium is large and the costs are larger.** Before costs the strangles made about 11% to 13% a year beyond the market, up in every fit year ([`results/round109/gross.json`](results/round109/gross.json)), as round 100's straddles did. Round 12's option costs (2% of the premium each way) take about 9 to 10 points of that, leaving a Newey-West t of 0.85 and 1.02 ([`results/round109/fit.json`](results/round109/fit.json)).
- **A first run had the hedge's sign reversed** (the futures doubled the strangle's delta in place of cancelling it, a market beta of 0.6). It was fixed and run again before the result was used for anything; neither run qualified.

## Round 110: credit-rating news

Dichev and Piotroski (2001) found that prices keep falling for months after a rating downgrade. Rating actions are not open to this project, but news of them is: round 110 took the GDELT articles whose organisations name both an F&O company and a rating agency (CRISIL, ICRA, CARE, India Ratings, Fitch, Moody's, S&P), and scored each share at each monthly expiry by their article-weighted mean tone on the 30 whole UTC days before, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round110_plan.md`](docs/round110_plan.md)), with round 10's book: long the best rating news, short the worst.

<!-- begin:round110 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 197. Credit-rating news | 5 | 12.4% | 16.2% | 1.00 | 4 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000254.
<!-- end:round110 -->

- **Thin and noisy.** A median of 39 shares a month had rating news in the fit years, so only the 5-a-side book passed the data check ([`results/round110/data_check.json`](results/round110/data_check.json)). It made 12.4% a year after costs and was up in 4 fit years of 5, but its months swung widely and the Newey-West t was 1.00 ([`results/round110/fit.json`](results/round110/fit.json)). GDELT found far fewer rating articles from 2021 on (about 1,350 to 2,500 a year in 2021 to 2025, against 4,600 to 7,100 a year in 2015 to 2020), so the test years would have had even fewer shares.

## Round 111: news with regulators and investigators

Firms named in enforcement actions keep losing value after the news (Karpoff, Lee and Martin 2008). Round 111 counted, for each F&O company and the 30 whole UTC days before each monthly expiry, its GDELT articles and those that also name SEBI, the RBI, the Enforcement Directorate, the CBI, the Serious Fraud Investigation Office, the income tax department, the Competition Commission or the company law tribunal, and scored shares with at least 5 articles by minus that share, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round111_plan.md`](docs/round111_plan.md)), with round 10's book.

<!-- begin:round111 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 198. Regulator and investigator news | 10 | −1.5% | 2.4% | −0.22 | 3 of 5 | no |
| 198. Regulator and investigator news | 20 | −2.8% | 1.1% | −0.49 | 2 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000253.
<!-- end:round111 -->

- **Nothing there.** Before costs the book made 2.4% and 1.1% a year with t below 0.4; after costs it lost ([`results/round111/fit.json`](results/round111/fit.json)).

## Round 112: speculative call buying

Heavy retail buying of options predicts lower stock returns (Bryzgalova, Pavlova and Sikorskaya 2023), and Indian retail traders favour cheap out-of-the-money contracts (Agarwal, Ghosh, Prabhala and Zhao 2025). Round 112 scored F&O shares on each monthly expiry day by the share of their next-expiry option contracts traded in calls struck at least 5% above the next-month future (100 contracts or more), under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round112_plan.md`](docs/round112_plan.md)), with round 10's book: long the least speculative call trading, short the most.

<!-- begin:round112 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 199. Speculative call buying | 10 | 20.3% | 24.2% | 2.02 | 5 of 5 | yes |
| 199. Speculative call buying | 20 | 17.6% | 21.4% | 2.16 | 4 of 5 | yes |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **−3.0%** | **−0.23** | **0.7337** | **3 of 6** |
| Twice the costs | −6.8% | −0.52 | 0.9240 | 1 of 6 |
| 2021 to 2023 | −6.2% | −0.44 | 0.8046 | 1 of 3 |
| 2024 on | 0.4% | 0.03 | 0.4757 | 2 of 3 |
| Long side | −0.1% | −0.01 | 0.5087 | 4 of 6 |
| Short side | −4.8% | −0.36 | 0.8420 | 3 of 6 |

The bar is p below 0.05 / 199 = 0.000251 by both Newey-West and a block bootstrap (p 0.7175), with a positive mean at 1.5 times the costs; the rule fails.
<!-- end:round112 -->

- **The fit did not carry into the test.** Both settings qualified in the fit years, with a market beta of about −0.5, so the shares with the most out-of-the-money call trading moved with the market more than those with the least. The frozen 20-a-side rule lost 3.0% a year from 2021, mostly in 2021 to 2023, and its short side lost 4.8% a year against the market ([`results/round112/test.json`](results/round112/test.json)).

## Round 113: implied volatility against its own year

Option traders compare a share's implied volatility with its own past year. Round 113 planned to score F&O shares on each monthly expiry day by the fraction of their daily at-the-money straddle volatilities over the 250 trading days before that lay below the day's value, with round 10's book: long the lowest, short the highest, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round113_plan.md`](docs/round113_plan.md)).

<!-- begin:round113 -->
No table: the data check failed, so nothing was fitted; the bar would have been p below 0.000250.
<!-- end:round113 -->

- **The data check failed.** The daily volatilities start in May 2016, so no share had 150 values in the year before any expiry until mid-2017: 12 of the 54 fit months scored fewer than 40 shares, more than the 10% the plan allows, and both settings were dropped ([`results/round113/data_check.json`](results/round113/data_check.json)). This should have been seen when the plan was written.

## Round 114: selling index straddles at the open of expiry day

Retail traders make up about 42% of Indian index option volume on expiry days and lose on it (Agarwal, Ghosh, Prabhala and Zhao 2025). Round 114, chosen after rounds 51 and 105, sold the at-the-money straddle that expires that day at the expiry day's open (the strike nearest the future's open) and let it settle against the future's close, with round 9's charges on the sale and no hedge, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round114_plan.md`](docs/round114_plan.md)).

<!-- begin:round114 -->
| Idea | Index | After costs a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 201. Straddles sold at expiry-day open | Nifty | 2.2% | 2.7% | 1.19 | 2 of 5 | no |
| 201. Straddles sold at expiry-day open | Bank Nifty | 3.6% | 4.4% | 1.02 | 2 of 5 | no |

Fit years: July 2016 to December 2020, each expiry day's profit in index points over the future's open, summed by month. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. Nothing qualified, so nothing was tested; the bar would have been p below 0.000249.
<!-- end:round114 -->

- **Too weak once settled correctly.** With one sale and no buy-back, costs take only about half a point a year, but after costs the Nifty made 2.2% a year (t 1.19) and Bank Nifty 3.6% (t 1.02), each up in 2 of 5 fit years ([`results/round114/fit.json`](results/round114/fit.json)). Index options settle against the index's close; on weekly expiries that are not a month's end no future expires that day, and the first run settled those trades against the next month's future, whose close sits above the index; across all the expiry-day trades the closes used were on average 0.14% above the index. That made the first run look better (3.4% and 6.0% a year, t 1.81 and 1.92; kept in [`results/round114/fit_first_run_future_settlement.json`](results/round114/fit_first_run_future_settlement.json)). The test years stay unseen for this trade.

## Round 115: expiry-day straddles on both indexes together

Round 115, chosen after round 114, held round 114's trade on the Nifty and Bank Nifty together: sell the at-the-money straddle at each expiry day's open and let it settle, the book's month being the mean of the two indexes' months, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round115_plan.md`](docs/round115_plan.md)).

<!-- begin:round115 -->
| Idea | Run | After costs a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 202. Expiry-day straddles, both indexes | settled at the index close | 2.9% | 3.5% | 1.15 | 3 of 5 | no |
| 202. Expiry-day straddles, both indexes | first run, settled at a future's close (wrong) | 4.7% | | 2.01 | 4 of 5 | (yes) |

Fit years: July 2016 to December 2020, the mean of the two indexes' monthly returns. A setting qualifies with a Newey-West t of at least 2 and more than half its years up. Settled correctly, nothing qualified, so nothing counts as tested; the bar would have been p below 0.000248.
<!-- end:round115 -->

- **The first run was wrong, and its pass does not stand.** Index options settle against the index's close. On weekly expiries that are not a month's end no future expires that day, and the first run of rounds 114 and 115 settled those trades against the next month's future, whose close sits above the index (across all the trades, the closes used were 0.14% above the index on average). That understated what the sold puts owed. The first run qualified in the fit (4.7% a year, t 2.01) and its frozen rule then made 5.5% a year in the test years with p 0.00000003, which would have passed. The error was found by checking the pass before reporting it, and the first run's files are kept in [`results/round115/`](results/round115/) with `first_run_future_settlement` in their names.
- **Settled correctly, it does not qualify.** Against the index close the book made 2.9% a year in the fit, t 1.15, up in 3 of 5 years ([`results/round115/fit.json`](results/round115/fit.json)), so nothing was frozen and nothing counts as tested. For description only, the corrected trade made 3.0% a year in 2021 to 2026 (Sharpe 1.24, p 0.005), which would not have cleared the bar of 0.000248 either ([`results/round115/after_correction_description_only.json`](results/round115/after_correction_description_only.json)).

## Round 116: physical momentum

Choi (2014) treated a share's log return as velocity and the inverse of its turnover as mass, and Sharma, Guhathakurta and Pal ([arXiv 2302.13245](https://arxiv.org/abs/2302.13245)) found the inverse-turnover-weighted mean of six monthly log returns profitable on NSE 500 shares from 2014 to 2021, before costs. Round 116 scored F&O shares at each monthly expiry by that mean over six 21-day blocks, with turnover as rupees traded over the share's price level, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round116_plan.md`](docs/round116_plan.md)), with round 10's book.

<!-- begin:round116 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 203. Physical momentum | 10 | 3.6% | 7.1% | 0.26 | 2 of 5 | no |
| 203. Physical momentum | 20 | 7.7% | 11.2% | 0.77 | 2 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000246.
<!-- end:round116 -->

- **Too weak among F&O shares.** Before costs the book made 7.1% and 11.2% a year, but after costs the Newey-West t was 0.26 and 0.77, up in 2 fit years of 5 ([`results/round116/fit.json`](results/round116/fit.json)). The first 5 fit months had too little history to score and were skipped, within the 10% the plan allows.

## Round 117: news network degree

Hu and Härdle ([arXiv 2108.05721](https://arxiv.org/abs/2108.05721)) found that an S&P 500 firm's degree in the past month's news network, the number of distinct firms named in the same articles, predicts a higher return the next month. Round 117 counted, for each F&O share, the other F&O shares named with it in GDELT articles in the last whole calendar month (round 104's pairs) and bought the highest degrees and sold the lowest among shares with at least one link, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round117_plan.md`](docs/round117_plan.md)), with round 10's book.

<!-- begin:round117 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 204. News network degree | 10 | −5.1% | −1.2% | −0.73 | 2 of 5 | no |
| 204. News network degree | 20 | −8.1% | −4.4% | −2.20 | 0 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000245.
<!-- end:round117 -->

- **The sign was the other way in India.** Both settings lost before and after costs, and the 20-a-side book lost in every fit year (t −2.20 after costs), so the US result did not carry over to F&O shares in 2016 to 2020 ([`results/round117/fit.json`](results/round117/fit.json)).

## Round 118: fading joint news coverage

Guo, Peng and Tao ([arXiv 1703.02715](https://arxiv.org/abs/1703.02715)) found that news naming several firms at once lifts their prices for a while, after which they reverse. Round 118, chosen after round 117, used round 117's news-network degree with the sign reversed: long the fewest links, short the most, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round118_plan.md`](docs/round118_plan.md)), with round 10's book.

<!-- begin:round118 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 205. Fading joint news coverage | 10 | −2.6% | 1.2% | −0.41 | 2 of 5 | no |
| 205. Fading joint news coverage | 20 | 1.0% | 4.7% | 0.29 | 2 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000244.
<!-- end:round118 -->

- **No edge either way.** Before costs the reversed book made 1.2% and 4.7% a year (t 0.19 and 1.29), and after costs it was near zero ([`results/round118/fit.json`](results/round118/fit.json)). Most of round 117's loss at 10 a side, and about half of it at 20 a side, was trading costs.

## Round 119: short index strangles in the last three days

Angarkhe (2026, SSRN 7733420) found that the premium in Nifty weekly options sits in the wings, and that short strangles held to expiry earned positive returns after charges. That paper covers 2020 to 2026, so none of its numbers were used. Round 119 sold, three trading days (three day files) before each expiry of the index's nearest options, the call above the future nearest (1 + w) times it and the put below nearest (1 − w) times it, held them to expiry and settled them against the index's close, with round 9's charges on the sale and no hedge, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round119_plan.md`](docs/round119_plan.md)).

<!-- begin:round119 -->
| Idea | Index | Width | After costs a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|---:|:---:|
| 206. Strangles, last three days | Nifty | 2% | −0.5% | −0.0% | −0.22 | 4 of 5 | no |
| 206. Strangles, last three days | Nifty | 3% | 0.2% | 0.7% | 0.11 | 4 of 5 | no |
| 206. Strangles, last three days | Bank Nifty | 2% | 5.9% | 6.6% | 2.33 | 4 of 5 | yes |
| 206. Strangles, last three days | Bank Nifty | 3% | 4.8% | 5.4% | 2.13 | 5 of 5 | yes |

Fit years: July 2016 to December 2020, each trade's profit in index points over the future's close at entry, summed by the month of expiry. A setting qualifies with a Newey-West t of at least 2 and more than half its years up.

| Test, January 2021 to November 2026 | After costs a year | Newey-West t | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **Bank Nifty, 2% (frozen)** | **6.4%** | **2.92** | **0.0023** | **6 of 6** |
| Twice the costs | 6.1% | 2.85 | 0.0029 | |
| 2021 to 2023 | 10.1% | | | |
| 2024 on | 2.7% | | | |

The bar is p below 0.05 / 206 = 0.000243; the rule fails. Worst test month: −3.2%.
<!-- end:round119 -->

- **The premium is real and steady, and not strong enough for this bar.** In the fit years the Nifty strangles made about nothing, while Bank Nifty made 5.9% (2%) and 4.8% (3%) a year after costs with t of 2.33 and 2.13 ([`results/round119/fit.json`](results/round119/fit.json)). The frozen Bank Nifty 2% rule then made 6.4% a year in the test years with a Sharpe ratio of 1.43 and no losing year; twice the costs barely changes it, because selling and holding to settlement trades once ([`results/round119/test.json`](results/round119/test.json)). Most of it came in 2021 to 2023 (10.1% a year); from 2024 on it made 2.7%. Bank Nifty's weekly options ended in November 2024, after which the rule trades only monthly expiries. With p 0.0023 against a bar of 0.000243, the rule fails.
- **Missing day files.** About 10% of trading days have no F&O file on disk, so "three files before expiry" is sometimes four or five trading days; the plan fixed the rule by files, and the test kept it.

## Round 120: promoter deals and buybacks in the news

Indian companies mostly have a controlling promoter group, and its trades in its own shares, its buybacks and its pledges of shares for loans are widely read as signals. The exchanges' disclosure files can't be downloaded here, so round 120 read these events from the words in GDELT news articles' web addresses, which for Indian business sites carry the headline, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round120_plan.md`](docs/round120_plan.md)). At each monthly expiry, shares with at least one such article in the last 30 or 60 days were bought (promoter buying, buyback) or sold (promoter selling or pledging) in equal rupees with round 83's event book. The plan named eleven years of fit; the F&O files before May 2016 are no longer on this machine, so a note added before the data check moved the fit to round 10's July 2016 to December 2020.

<!-- begin:round120 -->
| Idea | Window | Median shares flagged | Fit periods with 3 or more | Enough? |
|---|---:|---:|---:|:---:|
| 207. Promoter buying | 30 days | 1.0 | 19% | no |
| 207. Promoter buying | 60 days | 2.0 | 44% | no |
| 208. Buyback | 30 days | 6.0 | 80% | no |
| 208. Buyback | 60 days | 10.5 | 91% | yes |
| 209. Promoter selling or pledging | 30 days | 3.0 | 56% | no |
| 209. Promoter selling or pledging | 60 days | 6.0 | 91% | yes |

Data check on the 54 fit periods (expiries July 2016 to December 2020). Promoter buying had too few shares, so it was not fitted.

| Idea | Window | Beyond the market a year | Before costs | Newey-West t | Years up | Skipped | Qualifies? |
|---|---:|---:|---:|---:|---:|---:|:---:|
| 208. Buyback | 60 days | 11.8% | 13.5% | 0.91 | 2 of 5 | 5 | no |
| 209. Promoter selling or pledging | 60 days | 14.9% | 16.6% | 2.24 | 4 of 5 | 5 | yes |

Fit years, net of costs, judged beyond the market with the fit-year beta to the Nifty future. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Newey-West t | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **209, 60 days (frozen)** | **−14.9%** | **−2.39** | **0.9902** | **1 of 6** |

The bar is p below 0.05 / 209 = 0.000239; the rule fails. Worst test month: −25.2%.
<!-- end:round120 -->

- **The one fit that qualified reversed in the test.** Many of the shares flagged in the fit years were the troubled names of 2018 and 2019, such as Zee and DHFL. In 2021 to 2026 the flagged shares rose more than the market on average: the short book lost 20% a year before the market adjustment, and 13 of the 71 test months had fewer than 3 flagged shares and were flat ([`results/round120/test.json`](results/round120/test.json)).
- **News addresses are a rough stand-in for disclosures.** An address can mention a promoter's sale at another company, and many sales never make the news. The exchanges' own files would be the proper test, and they can't be read here.

## Round 121: buying stock futures after a large one-month fall

Parthasarathy and Sendilvelu (2022) found that Nifty 50 shares which fell more than 20% in a calendar month from 2000 to 2019 gained about 11.6% beyond the market over the next six months. Round 121 bought, at each monthly expiry, the stock futures that had fallen 20% or more over a period (with no such fall in the 6 periods before) and held them for H = 1, 3 or 6 periods, with round 83's event book, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round121_plan.md`](docs/round121_plan.md)).

<!-- begin:round121 -->
| Hold | Median shares held | Fit periods with 3 or more | Enough? |
|---:|---:|---:|:---:|
| 1 periods | 1.0 | 24% | no |
| 3 periods | 3.5 | 61% | no |
| 6 periods | 17.0 | 91% | yes |

Data check on the 54 fit periods (expiries July 2016 to December 2020), 233 falls of 20% or more in all.

| Hold | Beyond the market a year | Before costs | Newey-West t | Years up | Skipped | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 6 periods | −19.4% | −17.6% | −1.53 | 2 of 5 | 5 | no |

Fit years, net of costs, judged beyond the market with the fit-year beta to the Nifty future. Nothing qualified, so nothing was tested; the bar would have been p below 0.000238.
<!-- end:round121 -->

- **The shares that fell kept falling.** Only the six-period hold had enough shares; it lost 17.6% a year beyond the market before costs and 19.4% after ([`results/round121/fit.json`](results/round121/fit.json)). Among F&O shares in 2016 to 2020, a fall of a fifth in a month was followed by more falls, as momentum would predict, not by the rebound the study found among Nifty 50 shares in earlier years.

## Round 122: timing the Nifty from who holds index options

NSE's evening participant file also splits index option open interest by clients, domestic institutions, FIIs and proprietary desks. Rounds 14, 79 and 80 read only its futures columns. Round 122 scored each day by a participant's bullish share of index options, (calls long + puts short) over all four columns, and went long the Nifty near future when FIIs' share was above its trailing median (idea 211), or when clients' share was below theirs (idea 212), under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round122_plan.md`](docs/round122_plan.md)). Round 77's cache of the Nifty future back to 2010 is no longer on this machine, so the fit used October 2016 to December 2020.

<!-- begin:round122 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 212. Clients' option side, read the other way | median of 20 days, held 1 day | 15.1% | 19.9% | 1.66 | 3 of 5 | no |
| 212. Clients' option side, read the other way | median of 20 days, read every 5 days | 10.7% | 13.1% | 1.50 | 4 of 5 | no |
| 212. Clients' option side, read the other way | median of 60 days, held 1 day | 19.1% | 23.0% | 1.61 | 4 of 5 | no |
| 212. Clients' option side, read the other way | median of 60 days, read every 5 days | 15.1% | 17.1% | 1.62 | 4 of 5 | no |
| 211. FIIs' option side | median of 20 days, held 1 day | 1.7% | 5.6% | 0.26 | 3 of 5 | no |
| 211. FIIs' option side | median of 20 days, read every 5 days | 8.5% | 10.8% | 1.07 | 3 of 5 | no |
| 211. FIIs' option side | median of 60 days, held 1 day | 14.5% | 17.9% | 1.03 | 3 of 5 | no |
| 211. FIIs' option side | median of 60 days, read every 5 days | 12.4% | 14.4% | 1.12 | 3 of 5 | no |

Fit years: October 2016 to December 2020, the Nifty near future, beyond its buy-and-hold future with beta fitted on these years, readings from day t's participant file traded at day t+1's close. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000236.
<!-- end:round122 -->

- **Pointing the right way, short of the line.** Every setting earned money beyond the market after costs, and reading clients the other way did best (10.7% to 19.1% a year, t 1.50 to 1.66), but none reached a t of 2 ([`results/round122/fit.json`](results/round122/fit.json)). Four and a half fit years of daily timing on one index leave too little to tell such a signal from luck.

## Round 123: selling straddles where option buyers have kept losing

Heston, Jones, Khorram, Li and Mo (2023, Journal of Finance) found momentum in US delta-hedged straddle returns over the past 2 to 12 months. Round 12 had shown that a long-short straddle book loses to costs in India, so round 123 kept only the selling side: at each monthly expiry it sold round 12's daily-hedged at-the-money straddles on the K = 10 or 20 stocks of round 12's universe whose straddles, bought and hedged before costs, returned least over periods i−12 to i−2, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round123_plan.md`](docs/round123_plan.md)).

<!-- begin:round123 -->
| Idea | Setting | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---|---:|---:|---:|---:|:---:|
| 213. Straddles whose buyers kept losing | K = 10 | 1.0% | 12.8% | 0.17 | 1 of 4 | no |
| 213. Straddles whose buyers kept losing | K = 20 | 1.8% | 12.2% | 0.35 | 1 of 4 | no |

Fit periods only (expiries July 2017 to December 2020), one return per monthly expiry, per rupee of notional, net of round 12's costs, beyond the market with the fit-year beta. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of its periods skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000235.
<!-- end:round123 -->

- **The same story as round 12.** Before costs the book earned 12.8% and 12.2% a year beyond the market (t 2.40 and 2.38, every fit year up); round 12's charges and slippage of 2% of the premium each way left 1.0% and 1.8% ([`results/round123/fit.json`](results/round123/fit.json)). After costs the option legs themselves lost 7.0% and 2.1% a year of notional for K = 10 and 20. Ranking by past straddle returns did not add much to plain selling, which round 12 found earned about 13% before costs.

## Round 124: cash-and-carry on the dearest stock futures

Buying a share and selling its future locks in the gap between them until expiry, when the future settles at the share's close; India's arbitrage funds live on this trade. Round 124 ranked shares at each monthly expiry by the annualised gap between the next-month future and the share, and at the next close bought the shares and sold the futures of the N = 10 or 20 dearest, held to expiry, with dividends paid in the window added and NSE's 0.1% delivery tax charged, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round124_plan.md`](docs/round124_plan.md)). It was judged against the same trade before costs on every eligible stock, the market's own carry, so it has no market exposure.

<!-- begin:round124 -->
| Idea | Setting | Beyond the market's carry a year | Before costs | Newey-West t | Years up | The book itself, after costs | Qualifies? |
|---|---|---:|---:|---:|---:|---:|:---:|
| 214. Dearest futures, cash-and-carry | N = 10 | −1.3% | 3.8% | −4.21 | 0 of 5 | 1.6% | no |
| 214. Dearest futures, cash-and-carry | N = 20 | −1.8% | 3.3% | −6.31 | 0 of 5 | 1.1% | no |

Fit periods only (expiries July 2016 to December 2020), one return per monthly expiry per rupee of shares bought, net of costs of 0.43% a period, minus the same trade before costs on every eligible name. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of its periods skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000234.
<!-- end:round124 -->

- **The premium is real and small.** Before costs the dearest futures' carry beat the market's by 3.8% and 3.3% a year, with t of 12.0 and 11.3 and every year up ([`results/round124/gross.json`](results/round124/gross.json)). The whole trade costs 0.43% a month at retail rates (0.25% of it securities transaction tax: 0.1% buying the shares, 0.05% selling the future and 0.1% on delivery), about 5% a year. After costs the book earned 1.6% a year and trailed the market's carry by 1.3% (t −4.21).
- **Even with no slippage, the taxes alone come to about 3% a year,** which leaves well under 1% of the 3.8%. This is the clearest case in the project of an edge that exists and that a retail trader can't keep.

## Round 125: the dearest futures' carry, with the shares kept

Round 124's premium was real but its costs came from buying and selling the shares every month. Round 125, chosen from round 124's fit years (so its fit was a formality and only a test would have counted), kept the shares and rolled the futures the day before each monthly expiry: names stayed while they ranked in the top B × N by the futures' annualised gap, and shares were bought or sold only when a name entered or left, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round125_plan.md`](docs/round125_plan.md)).

<!-- begin:round125 -->
| Idea | Setting | Beyond the market's carry a year | Before costs | Newey-West t | Years up | Names replaced a month | Qualifies? |
|---|---|---:|---:|---:|---:|---:|:---:|
| 215. Dearest futures, shares kept | N = 10, top N | −1.6% | 4.3% | −3.92 | 0 of 5 | 77% | no |
| 215. Dearest futures, shares kept | N = 10, kept while in the top 2N | −0.8% | 4.4% | −2.08 | 1 of 5 | 64% | no |
| 215. Dearest futures, shares kept | N = 20, top N | −2.0% | 3.7% | −5.02 | 0 of 5 | 74% | no |
| 215. Dearest futures, shares kept | N = 20, kept while in the top 2N | −1.2% | 3.8% | −3.41 | 0 of 5 | 60% | no |

Fit periods only (rolls before the expiries of July 2016 to December 2020), net of costs, minus the same trade before costs on every eligible name. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of its periods skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000233.
<!-- end:round125 -->

- **Which futures are dear changes every month.** Even keeping names while they stayed in the top 2N, 60% to 64% of them were replaced each month (74% to 77% without the buffer), so the share trades that round 124 paid for were mostly still paid ([`results/round125/fit.json`](results/round125/fit.json)). The premium before costs was as large as round 124's; after costs, no setting beat the market's carry.

## Round 126: stocks on the edge of the market's network

Pozzi, Di Matteo and Aste (2013, arXiv 1306.0456) found that portfolios of stocks on the periphery of the market's correlation network did better than central ones. Round 126 planned to score each stock future by minus its average correlation with every other over 250 trading days and trade round 10's long-short book on it, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round126_plan.md`](docs/round126_plan.md)).

<!-- begin:round126 -->
| Fit periods | Median stocks scored | Fewest | Periods with fewer than 40 | Allowed |
|---:|---:|---:|---:|---:|
| 54 | 159 | 0 | 11 | 5 |

Data check on the fit periods (expiries July 2016 to December 2020). The score needs 250 trading days of returns and round 10's files start in May 2016, so the first periods have no scores. More than 10% of fit periods were short, so nothing was fitted or tested; the bar would have been p below 0.000231.
<!-- end:round126 -->

- **The plan didn't allow for the shorter history.** Round 10's daily files on this machine start in May 2016, so a 250-day score exists only from mid-2017; the plan's data check allows at most 10% of fit periods short and 20% were. The idea still counts as a test. A shorter window would have needed a new plan before the check, not after it.

## Round 127: order wins in the news

Indian business news reports large orders and contracts under headlines like "BEL bags orders worth ...". Round 127 read such wins from the words in GDELT articles' web addresses (an order or contract word with a winning word, and no court, tax, notice or cancellation word) and, at each monthly expiry, bought the stock futures of companies with at least one such article in the last 30 or 60 days, with round 120's event book, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round127_plan.md`](docs/round127_plan.md)).

<!-- begin:round127 -->
| Idea | Window | Median shares flagged | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|---:|:---:|
| 217. Order wins | 30 days | 9 | −9.5% | −7.7% | −0.88 | 1 of 5 | no |
| 217. Order wins | 60 days | 15 | −11.0% | −9.0% | −1.22 | 1 of 5 | no |

Fit years: expiries July 2016 to December 2020, net of costs, beyond the market with the fit-year beta to the Nifty future. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000230.
<!-- end:round127 -->

- **Order news didn't lead to gains.** The flagged shares were mostly engineering, defence, power and automobile companies (BHEL, L&T, BEL, Ashok Leyland, Tata Motors), a high-beta group (beta 1.26), and beyond the market they lost about 10% a year before and after costs ([`results/round127/fit.json`](results/round127/fit.json)). Any jump on the day of the news itself comes before this book can trade.

## Round 128: brokers' upgrades and downgrades in the news

Womack (1996) found that prices keep moving after brokers change their recommendations, for about a month after upgrades and up to six months after downgrades. Round 128 read upgrades and downgrades from the words in GDELT articles' web addresses (leaving out anything about credit, debt or rating agencies) and planned to buy the stock futures of upgraded companies and sell downgraded ones, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round128_plan.md`](docs/round128_plan.md)).

<!-- begin:round128 -->
| Window | Median upgraded | Median downgraded | Fit periods with 3 or more on each side | Enough? |
|---:|---:|---:|---:|:---:|
| 30 days | 7.0 | 3.5 | 56% | no |
| 60 days | 10.0 | 5.0 | 74% | no |

Data check on the 54 fit periods (expiries July 2016 to December 2020). The plan needed 3 or more shares on each side in at least 90% of periods for the 60-day window, so nothing was fitted or tested; the bar would have been p below 0.000229.
<!-- end:round128 -->

- **Too few downgrades in the news.** Brokers' downgrades of F&O companies made the news about half as often as upgrades (a median of 5 a period against 10 over 60 days), and in a quarter of fit periods fewer than 3 shares were on one side or the other ([`results/round128/data_check.json`](results/round128/data_check.json)). The idea still counts as a test.

## Round 129: buying after brokers' upgrades

Round 128 stopped at its data check, before any return was computed, because brokers' downgrades made the news too rarely. Round 129, built on that count alone, bought at each monthly expiry the stock futures of companies with an upgrade and no downgrade in the last 30 or 60 days of news, with round 120's event book, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round129_plan.md`](docs/round129_plan.md)).

<!-- begin:round129 -->
| Idea | Window | Median shares | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|---:|:---:|
| 219. Brokers' upgrades | 30 days | 7 | −5.0% | −3.2% | −0.63 | 1 of 5 | no |
| 219. Brokers' upgrades | 60 days | 10 | −10.5% | −8.6% | −1.60 | 1 of 5 | no |

Fit years: expiries July 2016 to December 2020, net of costs, beyond the market with the fit-year beta to the Nifty future. A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000228.
<!-- end:round129 -->

- **No drift after upgrades in the news.** The upgraded shares lost 3.2% and 8.6% a year beyond the market before costs ([`results/round129/fit.json`](results/round129/fit.json)). Any jump on the day of the news itself comes before this book can trade.

## Round 130: bonus issues and stock splits in the news

Ikenberry, Rankine and Stice (1996) found that US shares kept drifting up for a year after split announcements. Round 40 tried the Indian version with Yahoo's split records and found them too thin. Round 130 read bonus issues and splits from the words in GDELT articles' web addresses instead and planned to buy the stock futures of those companies from the next close to the next expiry, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round130_plan.md`](docs/round130_plan.md)).

<!-- begin:round130 -->
| Window | Median shares flagged | Fit periods with 3 or more | Enough? |
|---:|---:|---:|:---:|
| 30 days | 2.0 | 48% | no |
| 60 days | 5.0 | 76% | no |

Data check on the 54 fit periods (expiries July 2016 to December 2020). The plan needed 3 or more shares in at least 90% of periods for the 60-day window, so nothing was fitted or tested; the bar would have been p below 0.000227.
<!-- end:round130 -->

- **Still too few events.** Bonus issues and splits among F&O companies made the news for a median of 5 shares over 60 days, but in about a quarter of fit periods fewer than 3 were flagged ([`results/round130/data_check.json`](results/round130/data_check.json)). The idea still counts as a test.

## Round 131: the overnight tug of war

Akbas, Boehmer, Jiang and Koch (2022) split each day's return into its overnight part (previous close to open) and its daytime part (open to close), and found that US shares which more often than usual rose overnight and then fell during the day beat the rest the next month, by 0.92% a month between the top and bottom tenths. Round 131 scored each stock-futures stock by the share of the last 20 trading days that went that way, over its own average in the twelve 20-day blocks before, and bought the highest and sold the lowest, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round131_plan.md`](docs/round131_plan.md)).

<!-- begin:round131 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 221. Overnight tug of war | 10 | 2.7% | 6.6% | 0.34 | 3 of 5 | no |
| 221. Overnight tug of war | 20 | 1.8% | 5.7% | 0.32 | 3 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000226.
<!-- end:round131 -->

- **Too small among large shares.** The spread was positive before costs (5.7% to 6.6% a year) but far from significant, and round 10's costs took most of it. The US result was strongest among small shares, which stock futures leave out. The idea still counts as a test.

## Round 132: rising against falling average trade size

Small trades are mostly retail, and US studies find that shares swarmed by small traders do worse afterwards (Barber, Odean and Zhu 2009; Han and Kumar 2013; Barber, Huang, Odean and Schwarz 2022). Round 132 scored each stock-futures stock by the change in its shares' average trade size, last month against the year before, and bought the largest rises and sold the largest falls, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round132_plan.md`](docs/round132_plan.md)).

<!-- begin:round132 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 222. Average trade size rose | 10 | −8.0% | −4.1% | −1.16 | 1 of 5 | no |
| 222. Average trade size rose | 20 | −4.8% | −1.0% | −0.72 | 1 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000225.
<!-- end:round132 -->

- **The wrong way round, and weak.** Shares whose trade size fell (more small tickets) did a little better, not worse, even before costs (−1.0% to −4.1% a year for the planned side). A falling trade size in Indian large caps may mark rising interest of every kind rather than naive retail buying. The idea still counts as a test.

## Round 133: the trend factor

Han, Zhou and Zhu (2016) combined price trends over many horizons: each month they regressed share returns on eleven moving averages of the price (3 to 1,000 days, each over today's price), averaged the slopes over the past year, and bought the shares with the highest forecasts. It earned about 1.6% a month in the US and worked in China. Round 133 built the same forecast from NSE share prices back to 2007 and traded it in stock futures, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round133_plan.md`](docs/round133_plan.md)).

<!-- begin:round133 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 223. Trend factor | 10 | −9.9% | −6.1% | −0.76 | 2 of 5 | no |
| 223. Trend factor | 20 | −7.1% | −3.3% | −0.76 | 2 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000224.
<!-- end:round133 -->

- **No trend to learn among large Indian shares in these years.** The forecast lost before costs as well as after, and was up in 2 of 5 years. Single-horizon momentum and reversal rounds (52, 49, 78) had already found little among stock futures; combining horizons did not help. The idea still counts as a test.

## Round 134: reversal among drifting shares

Singha (2025, arXiv 2511.12490) reports that short-term reversal works far better among shares in a "drift regime", up on more than 60% of the last 63 days. Round 134 planned to test that conditioning on stock futures, buying last month's losers and selling its winners among drifting shares only, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round134_plan.md`](docs/round134_plan.md)).

<!-- begin:round134 -->
| Fit periods | Median drifting shares scored | Fewest | Periods with fewer than 20 | Allowed |
|---:|---:|---:|---:|---:|
| 54 | 7.5 | 1 | 51 | 5 |

Data check on the fit periods (expiries July 2016 to December 2020). Few stock-futures shares rise on more than 60% of 63 days, so the plan's minimum of 20 scored shares was missed in most periods and nothing was fitted or tested; the bar would have been p below 0.000223.
<!-- end:round134 -->

- **Too few drifting shares.** Among Indian stock-futures shares, rising on more than 60% of 63 days is rare: a median of 7.5 a period and as few as 1 ([`results/round134/data_check.json`](results/round134/data_check.json)). The idea still counts as a test.

## Round 135: Nifty ETFs bought at a discount

Petajisto (2017) found that US ETF prices stray from their asset values and drift back. Round 135 planned to buy Nifty ETFs on NSE when they closed unusually cheap against the index and hold them for 1 or 5 days against Nifty futures, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round135_plan.md`](docs/round135_plan.md)).

<!-- begin:round135 -->
| Fit days | Days with a Nifty tracker | Fit months | Months with a position | Needed |
|---:|---:|---:|---:|---:|
| 2693 | 1.2% | 132 | 1.5% | 90% and 90% |

Data check on January 2010 to December 2020. Securities ever found to track the Nifty: BSLNIFTY, HDFCNIFTY, ICICINIFTY, KOTAKNIFTY, MAN50ETF, NIFTY1, NIFTYBEES, NIFTYBETA, NIFTYETF, NIFTYIETF, SETFNIF50, UTINIFTETF. The plan's test (a 60-day correlation with the Nifty of at least 0.99, a slope of 0.95 to 1.05 and Rs 50 lakh a day traded) was met on too few days, so nothing was fitted or tested; the bar would have been p below 0.000222.
<!-- end:round135 -->

- **Nifty ETF closes followed the index loosely before 2020.** Nifty BeES, the only ETF trading Rs 50 lakh a day for most of the fit years, had a daily correlation with the Nifty of 0.92 to 0.97 and a slope of 0.85 to 0.93 in 2010 to 2016, against 0.99 from 2022, with a median daily gap of 0.11%. A plan that loosened the test after seeing this would be fitted to the data check, so the idea stops here and still counts as a test.

## Round 136: call against put open-interest growth

Fodor, Krieger and Doran (2011) found that US shares whose call open interest grew faster than their put open interest over a week did better afterwards, as if informed traders build option positions first. Round 136 scored each stock-futures stock at each monthly expiry by the 5-day growth of call open interest less that of put open interest in options expiring after that day, and bought the highest and sold the lowest, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round136_plan.md`](docs/round136_plan.md)).

<!-- begin:round136 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 226. Call against put open-interest growth | 10 | 5.6% | 9.5% | 1.32 | 4 of 5 | no |
| 226. Call against put open-interest growth | 20 | 5.2% | 9.1% | 2.22 | 3 of 5 | yes |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **5.5%** | **0.62** | **0.0624** | **4 of 6** |
| Twice the costs | 1.6% | 0.18 | 0.3241 | 4 of 6 |
| 2021 to 2023 | −0.5% | −0.05 | 0.5383 | 1 of 3 |
| 2024 on | 11.7% | 1.94 | 0.0002 | 3 of 3 |
| Long side | 5.8% | 0.57 | 0.1213 | 4 of 6 |
| Short side | −0.9% | −0.09 | 0.5847 | 3 of 6 |

The bar is p below 0.05 / 226 = 0.000221 by both Newey-West and a block bootstrap (p 0.0436), with a positive mean at 1.5 times the costs; the rule fails.
<!-- end:round136 -->

- **The closest out-of-sample result in many rounds, still far from the bar.** The frozen rule earned about what it earned on the fit (5.5% against 5.2% a year), mostly from the long side, but its p of 0.062 is hundreds of times the bar that 226 tests set, and it lost money in 2021 to 2023. Under METHOD rule 5 it is a candidate for a paper record, not a pass.

## Round 137: selling new stock-futures entrants

Miller (1977) argued that shares nobody can sell short run above value, and Chang, Cheng and Yu (2007) found Hong Kong shares fell once they could be sold short. In India, stock futures are the practical way to sell a share short, so round 137 planned to sell the futures of shares newly added to the F&O segment for their first 90 or 180 days, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round137_plan.md`](docs/round137_plan.md)).

<!-- begin:round137 -->
| Window | Median entrants held | Fit periods with 3 or more | Enough? |
|---:|---:|---:|:---:|
| 90 days | 0 | 17% | no |
| 180 days | 0 | 33% | no |

Entries found, by year: 2016: 3, 2017: 41, 2020: 6, 2021: 60, 2022: 2, 2024: 45, 2025: 33, 2026: 24. Data check on the 54 fit periods (expiries July 2016 to December 2020). NSE adds shares to the F&O segment in a few batches a year, so most periods had fewer than 3 recent entrants and nothing was fitted or tested; the bar would have been p below 0.000220.
<!-- end:round137 -->

- **Additions come in bursts.** The F&O files show 214 entries from 2016 to 2026, most in a few batches (60 in 2021, 45 in 2024), so the monthly book would have been flat in most fit periods ([`results/round137/data_check.json`](results/round137/data_check.json)). The idea still counts as a test.

## Round 138: timing the Nifty with cross-sectional tail risk

Kelly and Jiang (2014) measured each month's tail risk from the cross-section of daily share returns and found that high tail risk predicts high US market returns, as pay for bearing it. Round 138 measured the same thing across all NSE shares and held Nifty futures after high readings, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round138_plan.md`](docs/round138_plan.md)).

<!-- begin:round138 -->
| Low readings | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | −8.3% | −7.5% | −3.29 | 2 of 11 | 0.60 | no |
| short | −16.9% | −15.5% | −3.32 | 2 of 11 | 0.21 | no |

Fit years January 2010 to December 2020: long Nifty futures while the month's cross-sectional tail risk is above the median of earlier months, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000219.
<!-- end:round138 -->

- **A strong result with the opposite sign.** Months with a fat left tail across NSE shares were followed by weak Nifty months on the fit years, before costs as well (−7.5% and −15.5% a year). That is a fit-year finding, not a test; round 139 takes it up as its own idea under METHOD rule 3.

## Round 139: the Nifty after low tail risk

Round 138 found, on its fit years, that months with a fat left tail across NSE shares were followed by weak Nifty months. Round 139 took the reverse rule as its own idea, chosen from that fit result and nothing in the test years, and ran it once on 2021 to 2026, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round139_plan.md`](docs/round139_plan.md)).

<!-- begin:round139 -->
| High readings | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|:---:|
| flat | 7.4% | 8.0% | 2.92 | 8 of 11 | yes |
| short | 14.1% | 15.5% | 2.77 | 8 of 11 | yes |

Fit years January 2010 to December 2020 (the mirror of round 138, so qualifying there means little).

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule (flat after high readings)** | **4.6%** | **0.61** | **0.1008** | **3 of 6** |
| Twice the costs | 3.8% | 0.51 | 0.1423 | 3 of 6 |
| 2021 to 2023 | 2.5% | 0.32 | 0.2900 | 1 of 3 |
| 2024 on | 6.6% | 0.93 | 0.1128 | 2 of 3 |

The bar is p below 0.05 / 229 = 0.000218 by both Newey-West and a block bootstrap (p 0.0994), more than half the years up, and a positive mean at 1.5 times the costs; the rule fails.
<!-- end:round139 -->

- **The fit-year pattern weakened out of sample.** The rule kept a positive mean (4.6% a year beyond the market, 3.8% at twice the costs) but was up in only half the test years and its p of 0.10 is far above the bar. The idea counts as a test.

## Round 140: option-active stock futures in the expiry week

Stivers and Sun (2013) found that US shares with heavy option activity earn high returns in the week ending at the monthly option expiry, as market makers unwind hedges. Round 140 bought Indian stock futures with the most option open interest against their futures open interest, and sold the least, from 5 trading days before each monthly expiry to the expiry close, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round140_plan.md`](docs/round140_plan.md)).

<!-- begin:round140 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 230. Option-active futures, expiry week | 10 | −16.7% | −12.9% | −3.64 | 0 of 5 | no |
| 230. Option-active futures, expiry week | 20 | −12.3% | −8.4% | −3.98 | 0 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000217.
<!-- end:round140 -->

- **In India the option-heavy shares fell in the expiry week.** The book lost before costs in 4 of 5 years, the opposite of the US finding but in line with Hess (1982), who found that US optioned shares fell in the expiration week in 1978 to 1981 and more so with heavier option trading. That is a fit-year finding, not a test; round 141 takes it up as its own idea under METHOD rule 3.

## Round 141: selling option-active stock futures in the expiry week

Round 140 found, on its fit years, that Indian stock futures with heavy option open interest fell in the week to each monthly expiry against those with little. Round 141 took the reverse rule as its own idea, chosen from that fit result and from Hess (1982), under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round141_plan.md`](docs/round141_plan.md)).

<!-- begin:round141 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 231. Option-quiet futures, expiry week | 10 | 9.0% | 12.9% | 1.96 | 3 of 5 | no |
| 231. Option-quiet futures, expiry week | 20 | 4.6% | 8.4% | 1.48 | 2 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000216.
<!-- end:round141 -->

- **Costs took the edge below the line.** Before costs the reversed book earned 12.9% and 8.4% a year (t 2.80 and 2.73); round 10's costs, paid in full each month for one week's holding, brought the better setting to t 1.96, just under the plan's 2. Under METHOD the rule is not tested; loosening the line after seeing this would be fitting to the fit.

## Round 142: option-active stock futures in the week after expiry

Hess (1982) found that US optioned shares fell in the expiration week and recovered much of it in the next week. Round 142 bought the most option-active Indian stock futures, and sold the least, for the 5 trading days after each monthly expiry, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round142_plan.md`](docs/round142_plan.md)).

<!-- begin:round142 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 232. Option-active futures, week after expiry | 10 | −6.0% | −2.1% | −1.80 | 0 of 5 | no |
| 232. Option-active futures, week after expiry | 20 | −4.6% | −0.7% | −1.57 | 1 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000216.
<!-- end:round142 -->

- **No recovery.** The option-active shares did a little worse than the quiet ones in the week after expiry too, before costs as well. The idea counts as a test.

## Round 143: option-quiet against option-active stock futures, held all month

Rounds 140 to 142 found, on their fit years, that option-heavy Indian stock futures did worse than option-quiet ones around each monthly expiry. Round 143 took that as its own idea on the plain monthly book, which holds through both weeks for one month's costs, and ran it once on 2021 to 2026, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round143_plan.md`](docs/round143_plan.md)).

<!-- begin:round143 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 233. Option-quiet against option-active, all month | 10 | 16.3% | 20.2% | 2.68 | 3 of 5 | yes |
| 233. Option-quiet against option-active, all month | 20 | 11.7% | 15.6% | 2.42 | 4 of 5 | yes |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **−1.8%** | **−0.12** | **0.6116** | **2 of 6** |
| Twice the costs | −5.7% | −0.37 | 0.8133 | 2 of 6 |
| 2021 to 2023 | −11.6% | −0.71 | 0.9076 | 0 of 3 |
| 2024 on | 8.3% | 0.59 | 0.1627 | 2 of 3 |
| Long side | 3.0% | 0.26 | 0.2840 | 2 of 6 |
| Short side | −6.7% | −0.44 | 0.8752 | 3 of 6 |

The bar is p below 0.05 / 233 = 0.000215 by both Newey-West and a block bootstrap (p 0.6105), with a positive mean at 1.5 times the costs; the rule fails.
<!-- end:round143 -->

- **A fit-year pattern that did not last.** The book's fit-year beta was about −0.5: option-heavy shares are the high-beta, high-volatility ones, and 2016 to 2020 punished them. Out of sample the edge was gone. This is the clearest example in many rounds of why the fit alone counts for little.

## Round 144: the tone of quarterly-results news

Prices drift after earnings news, and the tone of news about a firm predicts its earnings and returns (Tetlock, Saar-Tsechansky and Macskassy 2008). Round 144 used the tone of each company's quarterly-results articles in GDELT over the last 90 days as a stand-in for its earnings surprise, and bought the most positive and sold the most negative, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round144_plan.md`](docs/round144_plan.md)).

<!-- begin:round144 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 234. Tone of results news | 10 | 2.6% | 6.3% | 0.40 | 3 of 5 | no |
| 234. Tone of results news | 20 | 0.0% | 0.0% | 0.00 | 0 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000214.
<!-- end:round144 -->

- **Results news is priced by the next close.** The spread was small and noisy before costs, as with the general news tone of rounds 94 and 97. GDELT found results news for a median of 62 stock-futures companies in a 90-day window, so the 20-a-side setting could never trade. The idea counts as a test.

## Round 145: drift after the price reaction to quarterly results

Shares keep drifting after their price reaction to earnings announcements (Chan, Jegadeesh and Lakonishok 1996; Brandt and others 2008). Round 145 dated each company's quarterly results from the first day of a burst of GDELT results news and planned to buy the largest reactions against the Nifty and sell the smallest, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round145_plan.md`](docs/round145_plan.md)).

<!-- begin:round145 -->
| Fit periods | Median stocks scored | Fewest | Periods with fewer than 40 | Allowed |
|---:|---:|---:|---:|---:|
| 54 | 54 | 19 | 11 | 5 |

Data check on the fit periods (expiries July 2016 to December 2020). A stock is scored only within 60 days of a results date that GDELT's results news reveals, so periods between results seasons had too few scored stocks, and nothing was fitted or tested; the bar would have been p below 0.000213.
<!-- end:round145 -->

- **Results seasons leave gaps.** GDELT dates results for a median of 54 stock-futures companies within 60 days of an expiry, but as few as 19 in months between seasons ([`results/round145/data_check.json`](results/round145/data_check.json)). The idea counts as a test.

## Round 146: peer momentum from return-based industries

Moskowitz and Grinblatt (1999) found that industry momentum explains much of stock momentum. With no industry codes for NSE shares, round 146 learned 20 industries each month by clustering stock-futures stocks on their market-adjusted daily returns over a year, and bought the stocks whose peers had risen most over six months, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round146_plan.md`](docs/round146_plan.md)).

<!-- begin:round146 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 236. Peer momentum | 10 | 3.2% | 7.1% | 0.43 | 3 of 5 | no |
| 236. Peer momentum | 20 | 4.5% | 8.4% | 0.73 | 3 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000212.
<!-- end:round146 -->

- **Weak before costs, weaker after.** Like plain momentum in round 52, peer momentum was positive but noisy among Indian large caps in 2016 to 2020, and round 10's costs took about half of it. The idea counts as a test.

## Round 147: following proprietary desks in index futures

SEBI's studies of derivative traders found that proprietary desks earn while individuals lose. Round 147 followed the desks' index-futures positions, long the Nifty when their long share was above its past-year median and short below, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round147_plan.md`](docs/round147_plan.md)).

<!-- begin:round147 -->
| Reading every | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 5 days | −7.4% | −5.4% | −1.93 | 1 of 8 | 0.60 | no |
| 20 days | −0.2% | 1.2% | −0.04 | 5 of 8 | 0.36 | no |

Fit years April 2013 to December 2020: long Nifty futures while proprietary desks' long share of index futures is above its median of the previous 250 file days, short below, read every 5 or 20 file days and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000211.
<!-- end:round147 -->

- **Desks' futures positions say little about direction.** One possible reason, not checked here, is that desks use index futures to hedge their option books, so the futures position need not be a view on the index. The 5-day reading lost before costs too. The idea counts as a test.

## Round 148: continuing overreaction

Byun, Lim and Yun (2016) found that a volume-weighted count of a share's up and down months over the past year predicts returns better than plain momentum. Round 148 built the same score for stock-futures stocks from NSE share files and bought the highest and sold the lowest, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round148_plan.md`](docs/round148_plan.md)).

<!-- begin:round148 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 238. Continuing overreaction | 10 | 6.0% | 9.9% | 0.55 | 2 of 5 | no |
| 238. Continuing overreaction | 20 | 8.4% | 12.3% | 0.99 | 3 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000210.
<!-- end:round148 -->

- **Positive but too noisy.** Before costs the book was up in 2 of 5 years with 10 names and 3 of 5 with 20, most of the gain came in 2019, and its months swung widely and the t-statistics stayed below 1. The idea counts as a test.

## Round 149: closes below the day's midpoint

Johnston (2019) found that when a share's close keeps rising faster than the midpoint of its day's high and low, it later earns less, and the reverse; Pagonidis (2014) saw the same direction day by day in equity ETFs. Round 149 averaged, over the last 21 share-file days, the log gap between each day's midpoint and close, bought the stock futures with the largest gap (closes below the middle) and sold the smallest, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round149_plan.md`](docs/round149_plan.md)).

<!-- begin:round149 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 239. Closes below the midpoint | 10 | −23.8% | −20.0% | −1.47 | 1 of 5 | no |
| 239. Closes below the midpoint | 20 | −11.1% | −7.3% | −1.04 | 1 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000209.
<!-- end:round149 -->

- **The wrong way round, but not strongly.** The book lost before costs in 4 of 5 years, with 2020 the only year up, and the t-statistics stayed between −1.5 and −0.7. Turning it round would have earned about 20% a year before costs with 10 a side, but after about 4% of costs its t would sit near 1, short of the bar to qualify, so no reversed version is run. The idea counts as a test.

## Round 150: sensitivity to India VIX

Ang, Hodrick, Xing and Zhang (2006) found that US stocks whose returns rose most when the VIX rose earned less afterwards, because they hedge market turmoil. Round 150 regressed each stock-futures share's daily returns on the Nifty's return and the daily change in India VIX over the last 21 or 63 days, bought the lowest VIX coefficients and sold the highest, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round150_plan.md`](docs/round150_plan.md)).

<!-- begin:round150 -->
| Idea | Stocks a side | Days | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|---:|:---:|
| 240. Sensitivity to India VIX | 10 | 21 | 0.9% | 4.7% | 0.08 | 2 of 5 | no |
| 240. Sensitivity to India VIX | 10 | 63 | −4.9% | −1.0% | −0.94 | 1 of 5 | no |
| 240. Sensitivity to India VIX | 20 | 21 | −7.8% | −3.9% | −0.90 | 1 of 5 | no |
| 240. Sensitivity to India VIX | 20 | 63 | −7.5% | −3.6% | −1.20 | 2 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000208.
<!-- end:round150 -->

- **No pattern in either direction.** Before costs the settings ranged from 4.7% to −3.9% a year with t-statistics under 0.6 in size, and after costs none made money with the steadier 63-day window. The idea counts as a test.

## Round 151: salience theory

Cosemans and Frehen (2021) found that stocks whose most eye-catching days, measured against the market's return, were gains are overvalued and later earn less, and the reverse. Round 151 computed their salience measure over the last 21 share-file days for each stock-futures share, with the paper's settings, bought the lowest and sold the highest, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round151_plan.md`](docs/round151_plan.md)).

<!-- begin:round151 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 241. Salience theory | 10 | −1.9% | 2.0% | −0.27 | 2 of 5 | no |
| 241. Salience theory | 20 | −6.9% | −3.1% | −1.15 | 1 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000207.
<!-- end:round151 -->

- **No pattern.** Before costs the two settings made 2.0% and −3.1% a year, with t-statistics under 0.6 in size, and the book was up in at most 2 of 5 years. The idea counts as a test.

## Round 152: timing the Nifty with return dispersion

Maio (2016) found that when US stock returns are widely spread around the market in a month, the market earns less the next month. Round 152 measured each month's cross-sectional standard deviation of NSE shares' monthly returns, held the Nifty future while it was below the median of earlier months and stood aside or went short otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round152_plan.md`](docs/round152_plan.md)).

<!-- begin:round152 -->
| High readings | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | −1.0% | −0.4% | −0.43 | 6 of 11 | 0.47 | no |
| short | −2.1% | −0.8% | −0.42 | 6 of 11 | -0.04 | no |

Fit years January 2010 to December 2020: long Nifty futures while the month's cross-sectional return dispersion is below the median of earlier months, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000207.
<!-- end:round152 -->

- **No sign of timing.** Before costs both versions earned about nothing beyond the market (−0.4% and −0.9% a year, t under 0.2 in size), and each was up in 6 of 11 years. The idea counts as a test.

## Round 153: timing the Nifty with the 52-week and record highs

Li and Yu (2012) found that the US market's nearness to its 52-week high predicts higher returns and its nearness to its record high predicts lower ones. Round 153 scored each month by the Sensex's nearness to its 52-week high less its nearness to its record since July 1997, held the Nifty future while the score was above the median of earlier months and stood aside or went short otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round153_plan.md`](docs/round153_plan.md)).

<!-- begin:round153 -->
| Low readings | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | 2.7% | 3.0% | 1.41 | 6 of 11 | 0.23 | no |
| short | 4.9% | 6.0% | 1.28 | 5 of 11 | -0.54 | no |

Fit years January 2010 to December 2020: long Nifty futures while the month's Sensex score (52-week nearness less record nearness) is above the median of earlier months, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000206.
<!-- end:round153 -->

- **The right direction, too weak to qualify.** The signal was up in only 30% of fit months; one possible reason, not checked here, is that the median of earlier months includes the long stretches after 2000 and 2008 when the index sat far below its record. Before costs the two versions made 3.0% and 6.0% a year beyond the market with t 1.54, up in 7 and 6 of 11 years. The idea counts as a test.

## Round 154: the busy month a year ago

Frazzini and Lamont (2007) found that US stocks earn more in the months they are expected to report earnings, predicted from the same month a year earlier, and most where volume is expected to jump. NSE share files carry no results dates, so round 154 used last year's trading instead: 12 times the share of the last year's rupees traded that fell in the 21 days lining up with the coming holding month. It bought the highest and sold the lowest, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round154_plan.md`](docs/round154_plan.md)).

<!-- begin:round154 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 244. The busy month a year ago | 10 | −3.3% | 0.5% | −0.43 | 3 of 5 | no |
| 244. The busy month a year ago | 20 | −1.6% | 2.3% | −0.21 | 2 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000205.
<!-- end:round154 -->

- **No pattern.** Before costs the two settings made 0.5% and 2.3% a year, with t-statistics under 0.4. Busy weeks a year ago may be a poor stand-in for results dates; the idea still counts as a test.

## Round 155: liquidity risk

Acharya and Pedersen (2005) found that stocks whose returns fall when the whole market turns illiquid earn more, as pay for that risk. Round 155 measured the market's daily illiquidity as the median Amihud ratio of stock-futures shares, regressed each share's daily returns over the last 252 days on the Nifty's return and the daily change in the log of that median, bought the shares with the most negative coefficient and sold the most positive, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round155_plan.md`](docs/round155_plan.md)).

<!-- begin:round155 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 245. Liquidity risk | 10 | −33.1% | −29.3% | −3.25 | 0 of 5 | no |
| 245. Liquidity risk | 20 | −23.6% | −19.7% | −3.14 | 0 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000204.
<!-- end:round155 -->

- **The reverse of the paper, and strong.** The book lost before costs too (29.3% and 19.7% a year, t −2.87 and −2.63) and was down in all five fit years, worst in 2018 and 2019. The Amihud ratio rises with the size of the day's moves, so the coefficient may partly measure how a share behaves on volatile days rather than illiquid ones; that was not checked here. The idea counts as a test.

## Round 156: shares that hold up when liquidity dries up

Round 155's rule lost heavily in every fit year. Round 156 took the reverse as its own idea, chosen from that fit and from nothing in the test years: it bought the stock futures whose shares held up best when the market turned illiquid and sold those that fell most, froze the best fit setting and ran it once on 2021 to 2026, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round156_plan.md`](docs/round156_plan.md)).

<!-- begin:round156 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 246. Liquidity hold-up | 10 | 25.4% | 29.3% | 2.49 | 4 of 5 | yes |
| 246. Liquidity hold-up | 20 | 15.8% | 19.7% | 2.11 | 3 of 5 | yes |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **−5.0%** | **−0.27** | **0.7723** | **2 of 6** |
| Twice the costs | −8.8% | −0.49 | 0.9070 | 2 of 6 |
| 2021 to 2023 | −5.8% | −0.33 | 0.7795 | 1 of 3 |
| 2024 on | −4.1% | −0.22 | 0.6444 | 1 of 3 |
| Long side | −0.0% | −0.00 | 0.5048 | 2 of 6 |
| Short side | −6.5% | −0.37 | 0.8576 | 3 of 6 |

The bar is p below 0.05 / 246 = 0.000203 by both Newey-West and a block bootstrap (p 0.7704), with a positive mean at 1.5 times the costs; the rule fails.
<!-- end:round156 -->

- **Another fit-year pattern that did not last.** The frozen book's fit-year beta was −0.43, and like round 143's it may have earned its fit-year gains by being short the high-beta shares that 2016 to 2020 punished, though that was not checked here. Out of sample its long side was flat against the market and its short side lost 6.5% a year. Its fit used the same years as round 155's, so the fit said little; only the test counted.

## Round 157: late-day price pressure

NSE's official close is the volume-weighted average of a share's last 30 minutes, so a last trade above it means buyers pushed the price up in the final minutes. Carhart, Kaniel, Musto and Reed (2002) found that such pressure at the close reverses. Round 157 averaged the log gap between each day's last trade and official close over the last 21 share-file days, bought the most negative and sold the most positive, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round157_plan.md`](docs/round157_plan.md)).

<!-- begin:round157 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 247. Late-day price pressure | 10 | 3.0% | 6.9% | 0.39 | 3 of 5 | no |
| 247. Late-day price pressure | 20 | −3.1% | 0.8% | −0.50 | 2 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000202.
<!-- end:round157 -->

- **No pattern.** The daily gap is tiny (a standard deviation of about 0.4%), and before costs the two settings made 6.9% and 0.8% a year with t-statistics under 0.9. The idea counts as a test.

## Round 158: the trend in trading activity

Haugen and Baker (1996) found that shares whose trading volume has been rising earn less. Rupee volume rises with the price and share volume jumps at splits, so round 158 measured activity by the number of trades: the log of the last 63 days' mean over the last 252 days' mean. It bought the shares whose trading had fallen most and sold those where it had risen most, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round158_plan.md`](docs/round158_plan.md)).

<!-- begin:round158 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 248. The trend in trading activity | 10 | 1.4% | 5.3% | 0.15 | 2 of 5 | no |
| 248. The trend in trading activity | 20 | 3.9% | 7.7% | 0.53 | 2 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000202.
<!-- end:round158 -->

- **The paper's direction, far too weak.** Before costs the two settings made 5.3% and 7.7% a year with t 0.55 and 1.06, and were up in at most 3 of 5 years. The idea counts as a test.

## Round 159: slow reaction to the rupee

Bartov and Bodnar (1994) found that firms exposed to the dollar react to its moves with a lag. Round 159 measured each stock-futures share's exposure to the dollar-rupee rate over 252 days (with the Nifty in the regression), multiplied it by the rupee's move over the last 21 days, bought the highest and sold the lowest, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round159_plan.md`](docs/round159_plan.md)).

<!-- begin:round159 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 249. Slow reaction to the rupee | 10 | −10.1% | −6.3% | −1.12 | 1 of 5 | no |
| 249. Slow reaction to the rupee | 20 | −5.8% | −1.9% | −1.01 | 2 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000201.
<!-- end:round159 -->

- **No slow reaction, if anything the reverse.** Before costs the two settings lost 6.3% and 1.9% a year, t −0.69 and −0.33, and were up in at most 2 of 5 years. The idea counts as a test.

## Round 160: continuing overreaction in the 200 most traded shares

Round 148's continuing-overreaction score pointed the paper's way on stock futures before costs but was too noisy. Round 160, chosen after that fit and from nothing in the test years, ran the same score on round 8's book: each month end, among the 200 most traded NSE shares, the 20 or 40 highest scores bought at the next close against a short in Nifty futures, fitted on 2010 to 2020, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round160_plan.md`](docs/round160_plan.md)).

<!-- begin:round160 -->
| Shares bought | Beyond the market a year | Before costs | Newey-West t | Years up | Turnover a year | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 20 | 2.8% | 6.3% | 0.73 | 7 of 11 | 6.0x | no |
| 40 | −1.8% | 1.3% | −0.51 | 4 of 11 | 5.1x | no |

Fit years January 2010 to December 2020: round 8's book of the 200 most traded NSE shares, the N with the highest continuing-overreaction score bought at the close after each month end against a short in Nifty futures, beyond the market with the fit-year beta. Turnover is the one-way share of capital traded a year. Nothing qualified, so nothing was tested; the bar would have been p below 0.000200.
<!-- end:round160 -->

- **Weak on the longer fit too.** Before costs the 20-share basket made 6.3% a year beyond the market (t 1.62, 7 of 11 years up), and trading about six times its capital a year cost it 3.5 points. The 40-share basket made almost nothing. The idea counts as a test.

## Round 161: drift after the biggest trading day

Shares keep drifting after their price reaction to earnings news (Brandt, Kishore, Santa-Clara and Venkatachalam 2008). Round 145 could not date results from GDELT, so round 161 dated each share's latest news from its own trading: the day in the last 63 with the most rupees traded against the median of the 60 days before, if at least three times that median. It scored the share's 3-day return less the Nifty's around that day and bought the 20 or 40 highest among the 200 most traded NSE shares against a Nifty short, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round161_plan.md`](docs/round161_plan.md)).

<!-- begin:round161 -->
| Shares bought | Beyond the market a year | Before costs | Newey-West t | Years up | Turnover a year | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 20 | −16.3% | −13.0% | −3.23 | 2 of 11 | 5.7x | no |
| 40 | −11.1% | −8.0% | −2.84 | 3 of 11 | 5.1x | no |

Fit years January 2010 to December 2020: round 8's book of the 200 most traded NSE shares, the N with the highest 3-day reaction around their biggest trading day bought at the close after each month end against a short in Nifty futures, beyond the market with the fit-year beta. Turnover is the one-way share of capital traded a year. Nothing qualified, so nothing was tested; the bar would have been p below 0.000199.
<!-- end:round161 -->

- **Reversal, not drift.** The shares that jumped most around their busiest day went on to lag the market, before costs too (13.0% and 8.0% a year below it, t −2.58 and −2.05), and after costs the book lagged in 9 and 8 of 11 years. Round 164 later found that the whole 200-share basket lagged the market by 5.8% a year before costs on these years, so these risers did about 7 points a year worse than an average share. A day of very heavy trading may as often be a rumour, a block deal or a tip as a results day, and those moves may fade; that was not checked here. The idea counts as a test.

## Round 162: buying the biggest falls on heavy trading

Round 161's biggest risers around a heavy-trading day lagged the market. Round 162, chosen from that fit and from nothing in the test years, bought the other end of the same ranking, the shares that fell most around their busiest day, expecting the fall to reverse, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round162_plan.md`](docs/round162_plan.md)).

<!-- begin:round162 -->
| Shares bought | Beyond the market a year | Before costs | Newey-West t | Years up | Turnover a year | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 20 | −10.2% | −6.8% | −2.51 | 4 of 11 | 5.9x | no |
| 40 | −10.2% | −7.0% | −2.92 | 3 of 11 | 5.3x | no |

Fit years January 2010 to December 2020: round 8's book of the 200 most traded NSE shares, the N with the lowest 3-day reaction around their biggest trading day bought at the close after each month end against a short in Nifty futures, beyond the market with the fit-year beta. Turnover is the one-way share of capital traded a year. Nothing qualified, so nothing was tested; the bar would have been p below 0.000198.
<!-- end:round162 -->

- **Both ends lagged.** The biggest fallers lost before costs too (6.8% and 7.0% a year below the market, t −1.67 and −2.01). Rounds 161 and 162 were read at first as saying that shares with a recent day of very heavy trading did worse whichever way their price moved. Round 164 later showed that the whole 200-share basket, bought in equal weights, lagged the market by 5.8% a year before costs on these years, so the fallers did about as well as any share and only the biggest risers did clearly worse. The idea counts as a test.

## Round 163: selling stock futures after a day of very heavy trading

Rounds 161 and 162 found that shares with a recent day of very heavy trading lagged the market whichever way their price moved. Round 163, chosen from those fits and from nothing in the test years, used round 20's book to bet against them: at each expiry it sold the 10 or 20 stock futures with the largest abnormal trading day in the last 63 share-file days and bought Nifty futures of the same total, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round163_plan.md`](docs/round163_plan.md)).

<!-- begin:round163 -->
| Futures sold | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---:|---:|---:|---:|---:|:---:|
| 10 | 8.6% | 11.5% | 0.93 | 2 of 5 | no |
| 20 | 2.0% | 4.9% | 0.28 | 3 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020. Round 20's book sells the n stock futures whose shares had the largest abnormal trading day in the last 63 share-file days and buys Nifty futures of the same total, beyond the market with the fit-year beta. Nothing qualified, so nothing was tested; the bar would have been p below 0.000198.
<!-- end:round163 -->

- **The right direction, too noisy.** Before costs the short book made 11.5% and 4.9% a year beyond the market (t 1.24 and 0.69), but was up in only 2 and 3 of 5 years. Its starting point was also partly wrong: round 164 found that rounds 161 and 162's 200-share basket lagged the market as a whole, so only the biggest risers on heavy trading had clearly done worse than other shares. The idea counts as a test.

## Round 164: buying shares with no day of heavy trading

Rounds 161 and 162 read as saying that shares with a recent day of very heavy trading lag the market. Round 164, chosen from those fits and from nothing in the test years, bought the opposite: the 20 or 40 of the 200 most traded NSE shares whose largest abnormal trading day in the last 63 share-file days was the smallest, against a Nifty short, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round164_plan.md`](docs/round164_plan.md)).

<!-- begin:round164 -->
| Shares bought | Beyond the market a year | Before costs | Newey-West t | Years up | Turnover a year | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 20 | −10.1% | −6.5% | −2.30 | 5 of 11 | 6.4x | no |
| 40 | −9.8% | −6.8% | −2.55 | 5 of 11 | 5.0x | no |

Fit years January 2010 to December 2020: round 8's book of the 200 most traded NSE shares, the N whose heaviest trading day in the last 63 was the least unusual bought at the close after each month end against a short in Nifty futures, beyond the market with the fit-year beta. Turnover is the one-way share of capital traded a year. Nothing qualified, so nothing was tested; the bar would have been p below 0.000197.
<!-- end:round164 -->

- **The universe itself lagged.** Before costs the calm shares lost 6.5% and 6.8% a year beyond the market. A check run after the fit (`r164.py baseline`), holding all 200 eligible shares in equal weights in the same book, lost 5.8% a year before costs (t −1.92) and 7.1% after, on the same years. So the calm shares did about as well as an average share, and much of what rounds 161 and 162 reported as lagging was the 200-share basket against the Nifty. Those two sections now say so. The idea counts as a test.

## Round 165: timing the Nifty with policy uncertainty in the news

Brogaard and Detzel (2015) found that high economic policy uncertainty, measured from the news as Baker, Bloom and Davis (2016) do, forecasts higher US market returns. GDELT tags articles with Baker, Bloom and Davis's word lists. Round 165 took each month's share of India articles tagged with all three of their economy, policy and uncertainty themes, held the Nifty future while it was above the median of earlier months and stood aside or went short otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round165_plan.md`](docs/round165_plan.md)). GDELT tagged no article with these themes before December 2015, so the plan was amended before any run to start the fit in January 2017.

<!-- begin:round165 -->
| Low readings | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | −1.3% | −0.5% | −0.58 | 1 of 4 | 0.91 | no |
| short | −0.7% | 0.4% | −0.19 | 3 of 4 | 0.83 | no |

Fit years January 2017 to December 2020: long Nifty futures while the month's India EPU news share is above the median of earlier months, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000196.
<!-- end:round165 -->

- **No sign of a premium.** Before costs the two versions made −0.5% and 0.4% a year beyond the market, and the fit has only four years. The EPU share also roughly doubled from 2025, which an expanding median would read as months of high uncertainty; the frozen rule would have had to live with that, but nothing qualified. The idea counts as a test.

## Round 166: selling stock futures after a jump on heavy trading

Round 161 found that, on 2010 to 2020, shares that jumped most around their heaviest trading day did about 7 points a year worse than an average share of the 200 most traded. Round 166, chosen from that fit and round 164's baseline and from nothing in the test years, sold the 10 or 20 stock futures with the largest such jump at each expiry and bought Nifty futures of the same total (round 20's book), froze the best fit setting and ran it once on 2021 to 2026, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round166_plan.md`](docs/round166_plan.md)).

<!-- begin:round166 -->
| Futures sold | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 10 | 17.7% | 20.6% | 2.09 | 4 of 5 | −0.48 | yes |
| 20 | 10.3% | 13.2% | 1.54 | 3 of 5 | −0.31 | no |

Fit years: monthly stock expiries July 2016 to December 2020. Round 20's book sells the n stock futures with the largest 3-day jump against the Nifty around their heaviest abnormal trading day of the last 63 share-file days and buys Nifty futures of the same total, beyond the market with the fit-year beta.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **−12.3%** | **−0.88** | **0.9839** | **2 of 6** |
| Twice the costs | −15.2% | −1.09 | 0.9957 | 1 of 6 |
| 2021 to 2023 | −12.8% | −0.89 | 0.9837 | 1 of 3 |
| 2024 on | −11.7% | −0.86 | 0.8907 | 1 of 3 |

The bar is p below 0.05 / 256 = 0.000195 by both Newey-West and a block bootstrap (p 0.9837), with a positive mean at 1.5 times the costs; the rule fails.
<!-- end:round166 -->

- **The third fit in a row with a negative beta to fail its test.** The frozen book's fit-year beta was −0.48, like rounds 143 and 156. In the test years it lost in 4 of 6 years and its Newey-West t was −2.18, so out of sample the rule lost about as reliably as it had made money in the fit. Its fit used years inside round 161's, so it said little; only the test counted.

## Round 167: closes above the day's midpoint, ranked against beta

Round 149's score lost heavily in its fit with a beta of +0.47, so its reverse would have been short beta, the kind of book that qualified and then failed in rounds 143, 156 and 166. Round 167, chosen from round 149's fit and those books' betas, reversed the score and each period regressed it across stocks on their 252-day betas to the Nifty, keeping only the residual (`scripts/round3/betaneutral.py`), under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round167_plan.md`](docs/round167_plan.md)).

<!-- begin:round167 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 257. Closes above the midpoint, against beta | 10 | 10.1% | 14.0% | 0.70 | 4 of 5 | no |
| 257. Closes above the midpoint, against beta | 20 | −2.4% | 1.5% | −0.24 | 4 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000195.
<!-- end:round167 -->

- **Without its beta, little was left.** Before costs the two settings made 14.0% and 1.5% a year with t 0.97 and 0.14, up in 4 of 5 years each, and the fit-year betas fell to −0.26 and −0.06. One possible reading, not checked here, is that much of what round 149 lost came from holding high-beta shares in years that punished them. The idea counts as a test.

## Round 168: return kurtosis

Amaya, Christoffersen, Jacobs and Vasquez (2015) found that stocks whose returns have fat tails earn more. Round 168 measured the kurtosis of each stock-futures share's daily returns over the last 63 share-file days, bought the highest and sold the lowest, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round168_plan.md`](docs/round168_plan.md)).

<!-- begin:round168 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 258. Return kurtosis | 10 | −9.7% | −5.9% | −0.98 | 2 of 5 | no |
| 258. Return kurtosis | 20 | −6.5% | −2.6% | −0.75 | 2 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000194.
<!-- end:round168 -->

- **The wrong way, weakly.** Before costs the two settings lost 5.9% and 2.6% a year, t −0.59 and −0.30, up in 2 of 5 years. The paper used intraday returns, which measure tails far better than 63 daily returns do. The idea counts as a test.

## Round 169: the call-put information ratio

Hilliard, Hilliard and Wu (2025) weight short-dated options' open interest by price and by the chance of expiring out of the money, and find that stocks with the largest call share of that total beat those with the smallest. Round 169 computed the same ratio from each stock's next-month options on every monthly expiry day, using each option's own implied volatility, bought the highest and sold the lowest, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round169_plan.md`](docs/round169_plan.md)).

<!-- begin:round169 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 259. Call-put information ratio | 10 | 9.2% | 13.0% | 1.06 | 4 of 5 | no |
| 259. Call-put information ratio | 20 | −3.5% | 0.4% | −0.57 | 1 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000193.
<!-- end:round169 -->

- **Some sign with 10 a side, none with 20.** Before costs the 10-a-side book made 13.0% a year (t 1.50, 4 of 5 years up); with 20 a side it made almost nothing, so the signal, if any, sits only at the extremes. The idea counts as a test.

## Round 170: four weak fit-year signals combined

Four recent stock-futures scores (peer momentum, continuing overreaction, the trend in trading activity and the call-put information ratio) each pointed their papers' way on 2016 to 2020 without qualifying. Round 170, chosen from those fits and from nothing in the test years, averaged their centred ranks each period (at least three of the four), bought the highest and sold the lowest, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round170_plan.md`](docs/round170_plan.md)). The four were picked for doing well on these very years, so this fit is flattered.

<!-- begin:round170 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 260. Four weak signals combined | 10 | 21.7% | 25.5% | 1.99 | 4 of 5 | no |
| 260. Four weak signals combined | 20 | 15.4% | 19.3% | 1.87 | 4 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000192.
<!-- end:round170 -->

- **Close, and with the same warning sign.** The fit fell just short of the rule (t 1.99), so the plan's line holds and nothing was tested. Its fit-year beta was −0.44, the profile of rounds 143, 156 and 166, which qualified on these years and then failed. The idea counts as a test.

## Round 171: the four weak signals combined, ranked against beta

Round 170's combination nearly qualified with a fit-year beta of −0.44, the profile of three books that qualified on 2016 to 2020 and failed their tests. Round 171, chosen from round 170's fit, regressed the combined score each period on the stocks' 252-day betas and used only the residual (`betaneutral.py`, as in round 167), under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round171_plan.md`](docs/round171_plan.md)).

<!-- begin:round171 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 261. Combined signals, against beta | 10 | 5.3% | 9.2% | 0.59 | 2 of 5 | no |
| 261. Combined signals, against beta | 20 | 1.6% | 5.5% | 0.25 | 2 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000192.
<!-- end:round171 -->

- **Without beta, little edge.** Before costs the beta-free book made 9.2% and 5.5% a year (t 1.03 and 0.85), and it was up in only 2 of 5 years with 10 a side. So most of round 170's fit came from leaning towards low-beta shares in years that paid for that, the same lean as rounds 143, 156 and 166. The idea counts as a test.

## Round 172: momentum ranked against beta

Momentum crashes because its winners and losers carry different betas (Grundy and Martin 2001; Daniel and Moskowitz 2016). Round 172 took each stock-futures share's return over the last year less the last month, regressed it each period on the stocks' 252-day betas and used the residual (`betaneutral.py`), so share returns from 2007 gave every fit period a full year of history, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round172_plan.md`](docs/round172_plan.md)).

<!-- begin:round172 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 262. Momentum against beta | 10 | 17.6% | 21.4% | 1.14 | 2 of 5 | no |
| 262. Momentum against beta | 20 | 13.5% | 17.4% | 1.32 | 4 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000191.
<!-- end:round172 -->

- **Larger, but not steadier.** Before costs the two settings made 21.4% and 17.4% a year (t 1.39 and 1.70). Ranking against past beta did not make the book's realised beta zero: its fit-year beta was still −0.47 and −0.34. Removing beta from the score's average does not equalise the betas of the extreme stocks the book holds, and past betas may also be a poor guide to the next month's; neither was checked here. The idea counts as a test.

## Round 173: momentum in a book with equal betas on both sides

Round 172's momentum book kept a fit-year beta of −0.47 after its score was ranked against beta. Round 173, chosen from that fit, sized the sides instead: each month the long side's weight times its mean 252-day beta equalled the short side's, with the weights adding to 2, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round173_plan.md`](docs/round173_plan.md)).

<!-- begin:round173 -->
| Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 10 | 11.2% | 15.0% | 0.68 | 2 of 5 | −0.39 | no |
| 20 | 9.9% | 13.7% | 1.03 | 2 of 5 | −0.29 | no |

Fit years: monthly stock expiries July 2016 to December 2020. Round 173's book buys the n stock futures with the highest 12-1 month momentum and sells the n lowest, sizing the sides so that each side's weight times its mean 252-day beta is the same, beyond the market with the fit-year beta. Nothing qualified, so nothing was tested; the bar would have been p below 0.000190.
<!-- end:round173 -->

- **Past betas did not hold.** Even with the sides balanced on their past betas at the start of each month, the book's fit-year beta was −0.39 and −0.29: the winners moved less with the market than their past betas said, or the losers more. Before costs it made 15.0% and 13.7% a year (t 0.92 and 1.44) and was up in at most 3 of 5 years. The idea counts as a test.

## Round 174: reversal within return-based industries

Hameed and Mian (2015) found that short-term reversal is strongest within industries. Round 174 used round 146's industries learned from returns (20 groups from 250 days of market-adjusted returns), scored each stock by minus its 21-day return less its group peers' mean, bought the highest and sold the lowest, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round174_plan.md`](docs/round174_plan.md)).

<!-- begin:round174 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 264. Reversal within industries | 10 | −3.0% | 0.8% | −0.37 | 2 of 5 | no |
| 264. Reversal within industries | 20 | −4.0% | −0.1% | −0.70 | 0 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000189.
<!-- end:round174 -->

- **No reversal.** Before costs the two settings made 0.8% and −0.1% a year, with t near zero. Monthly holding misses most of the reversal the paper finds at one month if it plays out within days; that was not checked here. The idea counts as a test.

## Round 175: timing the Nifty with the market's delivery share

A low share of traded quantity taken for delivery means trading is dominated by intraday speculation, and speculative pressure has been found to come with weaker Indian market returns. Round 175 took each month's rupee-weighted delivery share across NSE shares, held the Nifty future while it was above the median of the previous 24 months and stood aside or went short otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round175_plan.md`](docs/round175_plan.md)).

<!-- begin:round175 -->
| Low readings | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | −1.4% | −0.8% | −0.47 | 6 of 11 | 0.41 | no |
| short | −2.8% | −1.6% | −0.49 | 5 of 11 | -0.19 | no |

Fit years January 2010 to December 2020: long Nifty futures while the month's delivery share is above the median of the 24 before, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000189.
<!-- end:round175 -->

- **No timing value.** Before costs the two versions lost 0.8% and 1.6% a year beyond the market, t −0.29, up in 6 of 11 years. The idea counts as a test.

## Round 176: timing the Nifty with market turnover

Baker and Stein (2004) found that high market turnover, a sign that optimistic and irrational investors are active, predicts lower market returns. Round 176 took each month's mean daily rupees traded across NSE's EQ shares, held the Nifty future while it was below the median of the previous 24 months and stood aside or went short otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round176_plan.md`](docs/round176_plan.md)).

<!-- begin:round176 -->
| Low readings | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | −1.0% | −0.6% | −0.50 | 5 of 11 | 0.33 | no |
| short | −2.5% | −1.2% | −0.59 | 4 of 11 | -0.33 | no |

Fit years January 2010 to December 2020: long Nifty futures while the month's turnover is below the median of the 24 before, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000188.
<!-- end:round176 -->

- **No timing value.** Before costs the two versions lost 0.6% and 1.2% a year beyond the market, t −0.29. Turnover kept rising, so the signal read high-turnover in about 69% of fit months. The idea counts as a test.

## Round 177: timing the Nifty with average skewness

Jondeau, Zhang and Zhu (2019) found that when individual stocks' returns over a month have been skewed upwards on average, the market earns less the next month. Round 177 took each month's equal-weighted mean skewness of NSE shares' daily returns, held the Nifty future while it was below the median of earlier months and stood aside or went short otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round177_plan.md`](docs/round177_plan.md)).

<!-- begin:round177 -->
| High readings | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | −0.8% | −0.2% | −0.35 | 5 of 11 | 0.60 | no |
| short | −1.7% | −0.4% | −0.38 | 4 of 11 | 0.22 | no |

Fit years January 2010 to December 2020: long Nifty futures while the month's average share skewness is below the median of earlier months, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000187.
<!-- end:round177 -->

- **No timing value.** Before costs the two versions earned nothing beyond the market (−0.2% and −0.4% a year, t under 0.1 in size). The idea counts as a test.

## Round 178: timing the Nifty with average stock variance

Goyal and Santa-Clara (2003) found that the average variance of individual US stocks predicts higher market returns. Round 178 took each month's equal-weighted mean variance of NSE shares' daily returns, held the Nifty future while it was above the median of earlier months and stood aside or went short otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round178_plan.md`](docs/round178_plan.md)).

<!-- begin:round178 -->
| High readings | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | −0.5% | 0.0% | −0.22 | 4 of 11 | 0.51 | no |
| short | −1.2% | −0.0% | −0.27 | 4 of 11 | 0.04 | no |

Fit years January 2010 to December 2020: long Nifty futures while the month's average share variance is above the median of earlier months, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000187.
<!-- end:round178 -->

- **No timing value.** Before costs both versions earned nothing beyond the market (t near zero), up in 4 of 11 years. Rounds 152, 177 and 178 together found no market-timing value in the shape of the cross-section of Indian share returns. The idea counts as a test.

## Round 179: daytime reversal

Lou, Polk and Skouras (2019) found that a share's past daytime returns, from open to close, predict its future returns with the opposite sign to its overnight returns. Round 179 summed each stock-futures share's open-to-close log returns over the last 21 share-file days, bought the lowest and sold the highest, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round179_plan.md`](docs/round179_plan.md)).

<!-- begin:round179 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 269. Daytime reversal | 10 | −10.6% | −6.8% | −1.02 | 2 of 5 | no |
| 269. Daytime reversal | 20 | −5.8% | −1.9% | −0.64 | 2 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000186.
<!-- end:round179 -->

- **No reversal.** Before costs the two settings lost 6.8% and 1.9% a year, t −0.65 and −0.22. The idea counts as a test.

## Round 180: timing the Nifty with its overnight returns

Aboody, Even-Tov, Lehavy and Trueman (2018) found that high overnight returns, which carry individual investors' mood, are followed by low returns. Round 180 summed each month's Nifty close-to-open log returns from 2011 (Yahoo's earlier opens barely move), held the Nifty future while the sum was below the median of earlier months and stood aside or went short otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round180_plan.md`](docs/round180_plan.md)).

<!-- begin:round180 -->
| High readings | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | −5.1% | −4.6% | −1.72 | 1 of 8 | 0.56 | no |
| short | −10.4% | −9.2% | −1.75 | 1 of 8 | 0.13 | no |

Fit years January 2013 to December 2020: long Nifty futures while the month's sum of overnight Nifty returns is below the median of earlier months, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000185.
<!-- end:round180 -->

- **The reverse of the paper on these years.** Months of strong overnight gains were followed by better, not worse, Nifty months: the book lost before costs too (4.6% and 9.2% a year, t about −1.5) and was down in 7 of 8 years. Following overnight strength rather than fading it would have been chosen from this fit; its t would sit near 1.5 before costs, so no such round is planned. The idea counts as a test.

## Round 181: following domestic institutions in index futures

NSE's daily participant files show how many index futures domestic institutions (mutual funds, insurers, banks) hold long and short. Rounds 79, 80, 122 and 147 used FIIs', clients' and proprietary desks' positions. Round 181 followed DIIs: long the Nifty future while their net position, over all index futures longs, was above its median of the previous 250 file days, short otherwise, read every 5 or 20 file days, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round181_plan.md`](docs/round181_plan.md)).

<!-- begin:round181 -->
| Reading every | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 5 days | −0.5% | 1.0% | −0.11 | 4 of 8 | 0.13 | no |
| 20 days | 15.0% | 16.3% | 2.36 | 6 of 8 | −0.44 | yes |

Fit years April 2013 to December 2020: long Nifty futures while DIIs' net index futures position, over all index futures longs, is above its median of the previous 250 file days, short otherwise, read every 5 or 20 file days and traded at the next close, beyond the market with the fit-year beta.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **1.0%** | **0.07** | **0.4288** | **3 of 6** |
| Twice the costs | −0.2% | −0.01 | 0.5139 | 3 of 6 |
| 2021 to 2023 | −0.4% | −0.03 | 0.5210 | 1 of 3 |
| 2024 on | 2.5% | 0.16 | 0.3806 | 2 of 3 |

The bar is p below 0.05 / 271 = 0.000185 by both Newey-West and a block bootstrap (p 0.4356), with a positive mean at 1.5 times the costs; the rule fails.
<!-- end:round181 -->

- **Another negative-beta fit that did not last.** The frozen rule's fit-year beta was −0.44; one possible reason, not checked here, is that DIIs tend to add long positions after falls, so following them leans against the market's recent move. In the test years its gain was about zero. Its fit had a t of 2.36 on eight years, well short of what the bar needs, and the test shows why a fit alone counts for little.

## Round 182: foreign investors' stock futures positions as a market signal

NSE's daily participant files also show how many stock futures, across all stocks, foreign portfolio investors hold long and short. Earlier rounds used only the index futures and index options columns. Round 182 went long the Nifty future while FIIs' long share of stock futures was above its median of the previous 250 file days, short otherwise, read every 5 or 20 file days, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round182_plan.md`](docs/round182_plan.md)).

<!-- begin:round182 -->
| Reading every | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 5 days | −5.9% | −4.5% | −1.13 | 2 of 8 | 0.38 | no |
| 20 days | −9.6% | −8.5% | −1.77 | 3 of 8 | 0.51 | no |

Fit years April 2013 to December 2020: long Nifty futures while FIIs' long share of stock futures, across all stocks, is above its median of the previous 250 file days, short otherwise, read every 5 or 20 file days and traded at the next close, beyond the market with the fit-year beta. No setting qualified, so the test years were not run.
<!-- end:round182 -->

- **Following it lost money on the fit years.** Both settings lost beyond the market and were up in at most 3 of 8 years. Reading it the other way round would be a new idea chosen from this fit, and a t of 1.77 is far from the bar, so this round stops here.

## Round 183: following foreign investors' daily flows into Indian shares

NSDL publishes foreign portfolio investors' net purchases of Indian shares for each day, compiled from custodians' reports. Round 93 used only the monthly totals. Round 183 went long the Nifty future while the sum of the last five usable daily net equity flows through the stock exchanges was above its median of the previous 250 days, short otherwise, read every 1 or 5 trading days. Each day's figure was used only from the close of the next reporting day, because NSDL does not record when it publishes, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round183_plan.md`](docs/round183_plan.md)).

<!-- begin:round183 -->
| Reading every | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 1 day | −7.5% | −4.3% | −2.15 | 2 of 10 | −0.19 | no |
| 5 days | −10.0% | −7.7% | −2.66 | 3 of 10 | −0.21 | no |

Fit years January 2011 to December 2020: long Nifty futures while the sum of FPIs' last 5 reported daily net equity flows is above its median of the previous 250 days, short otherwise, read every 1 or 5 trading days and traded at the next close, beyond the market with the fit-year beta. No setting qualified, so the test years were not run.
<!-- end:round183 -->

- **The market did not follow the foreign buyers.** Both settings lost beyond the market, before costs too, and were up in 2 and 3 of 10 years. Fading the flows would have to be a new idea chosen from this fit, and after its costs it would have made only about 1% a year read daily and about 5% read weekly, short of a t of 2, so it was not planned.

## Round 184: buying the tax year's biggest losers

India's tax year ends on 31 March, and short-term losses on shares can be set against short-term gains. If investors sell losers in March to book those losses, the losers should bounce back in April, as US losers do in January (Reinganum 1983). Round 184 bought the N shares among the 200 most traded that fell most over the tax year, at the close after March's last trading day, against a Nifty futures short of the same value, and sold them at April's last close, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round184_plan.md`](docs/round184_plan.md)).

<!-- begin:round184 -->
| Shares bought | Beyond the market a year | Before costs | Average April | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 20 | −1.0% | −0.5% | −1.1% | −0.53 | 5 of 11 | no |
| 40 | −0.6% | −0.0% | −0.5% | −0.40 | 7 of 11 | no |

Fit years 2010 to 2020: at the close of March's last trading day, the N shares among the 200 most traded that fell most over the tax year, bought at the next close against a Nifty futures short and sold at April's last close, flat in other months, beyond the market with the fit-year beta. No setting qualified, so the test years were not run.
<!-- end:round184 -->

- **No April effect among the most traded shares.** Before costs the losers did no better than the Nifty in April: up in some years and down by 10% to 13% in April 2019. One possible reason, not checked here, is that the most traded shares are held mostly by investors who do not trade for tax, so any selling pressure falls on smaller shares outside this universe.

## Round 185: shares that close locked at their upper price limit

Most NSE shares outside the F&O segment can move only 2%, 5%, 10% or 20% a day. A share that closes at the top of its band, with the close equal to the day's high, has buyers left unfilled, and studies of daily price limits in Tokyo, China and Taiwan find prices keep moving the same way afterwards. Round 185 meant to buy such shares, among those trading at least Rs 50 lakh a day, at the first later close not itself locked, hedged with Nifty futures, and hold 5 or 20 days, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round185_plan.md`](docs/round185_plan.md)).

<!-- begin:round185 -->
| Fit months | Median purchases a month | Fewest | Months with 10 or more | Needed |
|---:|---:|---:|---:|---:|
| 132 | 27.5 | 2 | 89.4% | 90% |

Data check on the fit months (January 2010 to December 2020), with 5-day holding: purchases after a locked upper-limit close among shares trading at least Rs 50 lakh a day. Too many months had fewer than 10, so nothing was fitted or tested; the bar would have been p below 0.000182.
<!-- end:round185 -->

- **Too few liquid shares hit their limits in some months.** The median fit month had 27.5 purchases, but 14 of 132 months had fewer than 10, one more than the plan allowed. The plan's threshold is kept as written, so the round stops and still counts as a test.

## Round 186: locked upper closes, with a 5-purchase data check

Round 185 stopped at its data check, one month short of its 90% rule, before any return was computed. Round 186 ran the same rule, buying liquid NSE shares at the first close after a close locked at the top of their price band and holding them 5 or 20 days against a Nifty futures short, with the data check set at 5 purchases a month (97.7% of fit months passed), under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round186_plan.md`](docs/round186_plan.md)).

<!-- begin:round186 -->
| Held for | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 5 days | −130.1% | −106.6% | −11.58 | 0 of 11 | 0.24 | no |
| 20 days | −56.8% | −49.8% | −4.94 | 1 of 11 | 0.33 | no |

Fit years January 2010 to December 2020: liquid NSE shares bought at the first close after a close locked at the top of their price band that is not itself locked, hedged with a Nifty futures short, held 5 or 20 file days, equal weights, beyond the market with the fit-year beta. No setting qualified, so the test years were not run.
<!-- end:round186 -->

- **The opposite of delayed price discovery.** Of 4,526 purchases on 2010 to 2020 with 5-day holding, 60% lost money; the average lost 1.2% and the median 2.2% over the five days, before costs and before the hedge. The yearly figures are large because the book holds a handful of such shares each day and sums the daily averages. One possible reason, not checked here, is that many of these locked closes in mid-sized shares are pushed up by a few buyers and fade once they stop.
- **No way to sell it.** Shares with price bands are outside the F&O segment, and in India a share without futures cannot be sold short overnight except through the small securities-lending market, which this project has no data for. So the finding is a warning for buyers, not a strategy, and the idea counts as a test.

## Round 187: buying shares after a close locked at their lower price limit

Round 186 found that shares bought after a close locked at the top of their band fell back, but those shares cannot be sold short. Round 187 meant to test the mirror that can be traded with a purchase: buy liquid NSE shares after a close locked at the bottom of their band, at the next traded close (a locked lower close has sellers left over, so a purchase fills), hedged with Nifty futures, and hold 5 or 20 days, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round187_plan.md`](docs/round187_plan.md)).

<!-- begin:round187 -->
| Fit months | Median purchases a month | Fewest | Months with 5 or more | Needed |
|---:|---:|---:|---:|---:|
| 132 | 15.0 | 1 | 88.6% | 90% |

Data check on the fit months (January 2010 to December 2020), with 5-day holding: purchases after a locked lower-limit close among shares trading at least Rs 50 lakh a day. Too many months had fewer than 5, so nothing was fitted or tested; the bar would have been p below 0.000181.
<!-- end:round187 -->

- **Locked lower closes are rarer among liquid shares.** The median fit month had 15 purchases, but 15 of 132 months had fewer than 5, two more than the plan allowed, all of them between 2010 and 2014; one possible reason, not checked here, is that fewer shares cleared the Rs 50 lakh floor then. The threshold is kept as written, so the round stops and counts as a test.

## Round 188: a learned map from last month's daily returns

Reversal, lottery stocks, skewness and kurtosis are all functions of a share's daily returns over the past month. Cakici, Fieberg, Neszveda, Bianchi and Zaremba (2026) learn the map from those returns to next month's return directly. Round 188 did the same point in time: each month end from 2008, a regression of the next month's return on the last 21 daily returns sorted from largest to smallest, across round 8's 200 most traded shares; at each expiry, the mean of the slopes known by then (at least 36 months) scored round 10's stock futures, N a side, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round188_plan.md`](docs/round188_plan.md)).

<!-- begin:round188 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 278. A learned map from daily returns | 10 | 18.6% | 22.5% | 1.23 | 3 of 5 | no |
| 278. A learned map from daily returns | 20 | 14.5% | 18.3% | 1.50 | 3 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000180.
<!-- end:round188 -->

- **Mostly a bet against beta again.** The book's fit-year beta was −0.80 and −0.64. The learned weights add up to about 0.32, a mild lean toward last month's winners, with large weights of alternating sign on neighbouring sorted returns, which look like noise from 21 closely related inputs. Its t of 1.2 and 1.5 is well short of 2, so nothing was frozen.

## Round 189: timing the Nifty with the market's share of locked upper closes

Round 186 showed that shares closing locked at their upper price limit fall back afterwards, a sign of speculative buying. Measures of speculative mood across a market predict lower returns for the market as a whole (Baker and Wurgler 2006). Round 189 counted, each month, locked upper closes per NSE share-day and held the Nifty future while the count was at or below its median of the previous 24 months, stepping aside or going short above it, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round189_plan.md`](docs/round189_plan.md)).

<!-- begin:round189 -->
| Frothy months | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | −2.7% | −2.2% | −1.15 | 4 of 11 | 0.34 | no |
| short | −5.5% | −4.3% | −1.14 | 4 of 11 | −0.33 | no |

Fit years January 2010 to December 2020: long Nifty futures while the month's share of locked upper closes is at or below the median of the 24 before, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000179.
<!-- end:round189 -->

- **Froth in small shares did not warn about the Nifty.** Both settings were up in only 4 of 11 years, before costs as well. The shares that lock at their limits are mostly small and outside the Nifty, and months when many of them did were, if anything, followed by better months for the large shares. The idea counts as a test.

## Round 190: fading foreign investors' daily flows, held longer

Round 183 found that following foreign investors' daily net purchases lost money on the fit years, before costs too, but fading them every 5 days would have paid only about 5% a year after costs. Round 190 faded the same reading (short the Nifty future when the 5-day sum of flows was above its median of the previous 250 days, long when below) and held each position for 20 or 60 trading days, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round190_plan.md`](docs/round190_plan.md)).

<!-- begin:round190 -->
| Reading every | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 20 days | 0.4% | 1.7% | 0.07 | 5 of 10 | −0.22 | no |
| 60 days | −0.7% | 0.5% | −0.09 | 5 of 10 | −0.17 | no |

Fit years January 2011 to December 2020: short Nifty futures while the sum of FPIs' last 5 reported daily net equity flows is above its median of the previous 250 days, long otherwise, read every 20 or 60 trading days and traded at the next close, beyond the market with the fit-year beta. No setting qualified, so the test years were not run.
<!-- end:round190 -->

- **The reversal lasts days, not weeks.** Read once a month or once a quarter, the faded flows earned 1.7% and 0.5% a year before costs and about nothing after. Whatever push the market gets back after heavy foreign buying is over well within a month. The idea counts as a test.

## Round 191: fading only extreme weeks of foreign investors' daily flows

Rounds 183 and 190 found that the Nifty went against foreign investors' recent daily purchases for a few days, but that trading every week cost most of the gain. Round 191 traded only the extreme weeks: every 5 trading days, short the Nifty future when the 5-day sum of flows was above the 80th or 90th percentile of the previous 250 sums, long when below the 20th or 10th, flat otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round191_plan.md`](docs/round191_plan.md)).

<!-- begin:round191 -->
| Percentile | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 80th | −1.0% | 0.3% | −0.27 | 4 of 10 | 0.24 | no |
| 90th | 0.1% | 0.8% | 0.02 | 5 of 10 | 0.17 | no |

Fit years January 2011 to December 2020: every 5 trading days, short Nifty futures while the sum of FPIs' last 5 reported daily net equity flows is above the given percentile of the previous 250 sums, long while below the mirror percentile, flat between, traded at the next close, beyond the market with the fit-year beta. No setting qualified, so the test years were not run.
<!-- end:round191 -->

- **The reversal was not in the extremes.** Before costs the two settings earned 0.3% and 0.8% a year. Whatever round 183's faded book earned came from ordinary weeks, spread thinly, not from the weeks of heaviest buying or selling, so it cannot be traded cheaply this way. The idea counts as a test.

## Round 192: long-term winners in stock futures

Round 69 found, on 2013 to 2020, that in Indian stock futures the shares that rose most over the three years before the last one kept beating those that fell most (buying the losers lost 25% to 28% a year, t −3.5), and so never ran on 2021 to 2026. Round 192 turned that rule round on round 10's long-short book: buy the N futures with the highest compounded share return over share-file days 253 to 756 before each expiry, sell the N lowest, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round192_plan.md`](docs/round192_plan.md)). Its fit years lie inside the years it was chosen from, so its fit was a check rather than new evidence.

<!-- begin:round192 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 282. Long-term winners | 10 | 12.9% | 16.7% | 1.45 | 3 of 5 | no |
| 282. Long-term winners | 20 | 15.8% | 19.6% | 1.93 | 3 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000177.
<!-- end:round192 -->

- **The 2016 to 2020 part of round 69's pattern was weaker.** Before costs the book made 16.7% and 19.6% a year (t 1.88 and 2.41). One possible reason it falls short of round 69's t of 3.5, not checked here, is that more of that came from 2013 to 2016, years this round cannot fit on because NSE's F&O files before mid-2016 are no longer here. After costs the 20-a-side setting's t of 1.93 is just under the plan's 2, and the rule holds, so nothing was frozen. Like rounds 166 and 181, the book leaned against the market (beta −0.42).

## Round 193: timing the Nifty with fear abroad (the US VIX)

Money flows into emerging markets with global risk appetite, which the US VIX measures (Rey 2013; Bekaert, Hoerova and Lo Duca 2013), so months of fear abroad might be good times to own Indian shares. Round 193 read, at each month's last NSE trading day, the VIX close of the latest US session dated before it, and held the Nifty future while that reading was above its median of the previous 24 months, flat or short otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round193_plan.md`](docs/round193_plan.md)).

<!-- begin:round193 -->
| Calm months | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | 0.5% | 1.1% | 0.22 | 6 of 11 | 0.67 | no |
| short | 0.9% | 2.2% | 0.19 | 6 of 11 | 0.35 | no |

Fit years January 2010 to December 2020: long Nifty futures while the month's US VIX reading is above the median of the 24 before, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000177.
<!-- end:round193 -->

- **No premium for buying through fear abroad.** Before costs the two settings made 1.1% and 2.2% a year, up in 6 of 11 years. Over these years a fearful reading told nothing useful about the Nifty's next month. The idea counts as a test.

## Round 194: dear-looking against cheap-looking share prices in stock futures

Birru and Wang (2016) find that investors overpay for shares with a low price per share, expecting more room to rise, and that those shares earn less later. NSE sizes each stock future's lot to about the same rupee value, so a futures book can buy and sell by price per share without a skew in rupees. Round 194 bought the N stock futures with the highest price per share at each monthly expiry and sold the N lowest, on round 10's book, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round194_plan.md`](docs/round194_plan.md)).

<!-- begin:round194 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 284. Nominal price | 10 | 27.0% | 30.8% | 2.24 | 5 of 5 | yes |
| 284. Nominal price | 20 | 24.9% | 28.8% | 2.56 | 3 of 5 | yes |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped.

| Test, January 2021 to November 2026 | Beyond the market a year | Sharpe | One-sided p | Years up |
|---|---:|---:|---:|---:|
| **The frozen rule** | **−6.9%** | **−0.40** | **0.8972** | **2 of 6** |
| Twice the costs | −10.8% | −0.62 | 0.9748 | 1 of 6 |
| 2021 to 2023 | −14.5% | −0.73 | 0.9890 | 0 of 3 |
| 2024 on | 0.8% | 0.06 | 0.4582 | 2 of 3 |
| Long side | −1.2% | −0.12 | 0.6179 | 3 of 6 |
| Short side | −7.9% | −0.48 | 0.9219 | 1 of 6 |

The bar is p below 0.05 / 284 = 0.000176 by both Newey-West and a block bootstrap (p 0.8847), with a positive mean at 1.5 times the costs; the rule fails.
<!-- end:round194 -->

- **Another negative-beta fit that did not last.** The frozen book's fit-year beta was −0.61: the low-priced futures it sold moved more with the market than the high-priced ones it bought, and 2016 to 2020 rewarded that lean. From 2021 the low-priced futures rose faster than the market, and the short side lost 7.9% a year against it. It is the fifth fit-qualifier with a clearly negative fit beta to fail its test, after rounds 143, 156, 166 and 181, so a lean against high-beta shares in 2016 to 2020 should be read as a warning, not as an edge.

## Round 195: the Supertrend rule on Nifty futures

Supertrend, a trailing line set three average true ranges from the day's midpoint, is among the trend rules most used by Indian retail traders and is built into Indian brokers' charting tools. Like round 10's build-up and put-call rules, it is a practitioners' rule with no academic support. Round 195 held the Nifty future while Supertrend (10-day range, multiple 3) on the Nifty's daily high, low and close pointed up, flat or short while it pointed down, traded at the next close, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round195_plan.md`](docs/round195_plan.md)).

<!-- begin:round195 -->
| Down trend | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | 1.2% | 2.1% | 0.47 | 8 of 13 | 0.43 | no |
| short | 2.6% | 4.2% | 0.50 | 8 of 13 | −0.13 | no |

Fit years January 2008 to December 2020: long Nifty futures while the Supertrend (10-day ATR, multiple 3) is up, flat or short otherwise, read at each close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000175.
<!-- end:round195 -->

- **No trend worth trading on the Nifty.** Before costs Supertrend made 2.1% and 4.2% a year, up in 8 of 13 years, and costs took about half of it. Round 5's moving-average and time-series momentum rules on the Nifty did not pass either. The idea counts as a test.

## Round 196: the 2-day RSI pullback rule on Nifty futures

Connors and Alvarez (2009) popularised buying an index after a sharp two-day pullback, a 2-day RSI below 10, and selling once it bounces above 70; retail traders in India use it widely. Round 196 held the Nifty future from a close with the 2-day RSI below 5 or 10 until a close with it above 70, flat otherwise, traded at the next close, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round196_plan.md`](docs/round196_plan.md)).

<!-- begin:round196 -->
| In below | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 5 | −2.5% | −1.7% | −1.07 | 6 of 13 | 0.33 | no |
| 10 | −1.2% | −0.0% | −0.49 | 5 of 13 | 0.42 | no |

Fit years January 2008 to December 2020: long Nifty futures from a close with the Nifty's 2-day RSI below the threshold until a close with it above 70, flat otherwise, traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000175.
<!-- end:round196 -->

- **No pullback premium a day later.** Before costs the rule made −1.7% and 0.0% a year. With a threshold of 10 it held the future about a quarter of the fit days. Connors' version buys at the very close that shows the dip, which this project's rule 1 does not allow with daily data, and whatever bounce there is seems to come within that first day. The idea counts as a test.

## Round 197: long-term winners against their return-based industry

Round 192's long-term winners came close to qualifying (t 1.93) with a fit-year beta of −0.42, the lean toward shares that move less with the market that has failed every test so far. Shares in one industry tend to have similar betas, so measuring each share against its own industry takes out much of that lean. Round 197 grouped stock-futures shares into 20 return-based industries at each expiry (round 174's clustering) and scored each by its long-term return less its group peers' mean, on round 10's book, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round197_plan.md`](docs/round197_plan.md)).

<!-- begin:round197 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 287. Long-term winners against their industry | 10 | 5.7% | 9.5% | 0.82 | 3 of 5 | no |
| 287. Long-term winners against their industry | 20 | 2.7% | 6.6% | 0.41 | 2 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000174.
<!-- end:round197 -->

- **Round 192's near miss was mostly the lean.** Within industries the book's beta was −0.06 and −0.14, and before costs it made 9.5% and 6.6% a year (t 1.38 and 1.00), against round 192's 16.7% and 19.6%. Most of what round 192 found was the difference between industries, and between shares with high and low betas, not within-industry momentum. The idea counts as a test.

## Round 198: timing the Nifty with market breadth

Technicians read breadth, the share of stocks that rise, as a sign of how widely a move is shared (Zweig 1986). Round 198 meant to read, each month, advances less declines over their sum among NSE share-days with at least Rs 50 lakh traded, and hold the Nifty future while that was above its median of the previous 24 months, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round198_plan.md`](docs/round198_plan.md)).

<!-- begin:round198 -->
| Fit months | Months with a reading | Needed |
|---:|---:|---:|
| 132 | 56.1% | 90% |

Data check on the fit months (January 2010 to December 2020). A month counts only with at least 10,000 share-days of Rs 50 lakh or more traded, and a reading needs 20 such months among the 24 before it; too many months fell short, all of them in 2011 to 2014, so nothing was fitted or tested; the bar would have been p below 0.000174.
<!-- end:round198 -->

- **The floor was set too high for the early years.** 20 of 132 fit months, all in 2011 to 2014, had fewer than the 10,000 counted share-days the plan required, and because each reading also needs 20 good months among the 24 before it, the gaps spread to 44% of months. The threshold is kept as written, so the round stops and counts as a test.

## Round 199: market breadth, with a floor of 5,000 share-days

Round 198 stopped at its data check before any return was computed. Round 199 ran the same breadth rule (advances less declines over their sum among share-days with at least Rs 50 lakh traded; long the Nifty future while above its 24-month median, flat or short otherwise) with a floor of 5,000 counted share-days a month, which every month from 2008 to 2020 clears, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round199_plan.md`](docs/round199_plan.md)).

<!-- begin:round199 -->
| Narrow months | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | 0.7% | 1.4% | 0.28 | 6 of 11 | 0.28 | no |
| short | 1.2% | 2.7% | 0.27 | 5 of 11 | −0.43 | no |

Fit years January 2010 to December 2020: long Nifty futures while the month's breadth is above the median of the 24 before, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000173.
<!-- end:round199 -->

- **Broad months were not followed by better ones.** Before costs the two settings made 1.4% and 2.7% a year, up in 7 and 6 of 11 years. Breadth tells about as much about the Nifty's next month as the other market-wide readings tried in rounds 175 to 178 and 189, which is little. The idea counts as a test.

## Round 200: the quarter's losers in the first week of the next quarter

Fund managers who report holdings at quarter ends sell their losers before the report, and the selling stops once the quarter turns, so the quarter's losers bounce in the first days of the next one (Lakonishok, Shleifer, Thaler and Vishny 1991; Ng and Wang 2004). Round 200 bought the N shares among the 200 most traded that fell most over each quarter, at the close after the quarter's last month end, against a Nifty futures short of the same value, and sold them five trading days later, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round200_plan.md`](docs/round200_plan.md)).

<!-- begin:round200 -->
| Shares bought | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|:---:|
| 20 | 2.6% | 4.6% | 1.55 | 8 of 11 | no |
| 40 | 1.6% | 3.6% | 1.11 | 8 of 11 | no |

Fit years 2010 to 2020: at each quarter's last month end, the N shares among the 200 most traded that fell most over the quarter, bought at the next close against a Nifty futures short and sold 5 share-file days later, flat between, beyond the market with the fit-year beta. No setting qualified, so the test years were not run.
<!-- end:round200 -->

- **The bounce is there, and too small to pay for the trade.** Before costs the book was up in 9 and 8 of 11 years with a beta near zero, so the quarter-turn bounce among Indian losers looks real. But buying and selling shares every quarter, with the 0.1% transaction tax each way and round 8's slippage, took about two points a year of the four. Round 184's April-only version found nothing, so the bounce seems to belong to the first days of a quarter rather than to the tax year. The idea counts as a test.

## Round 201: the month's losers in stock futures over the first week of the next month

Round 200 found a bounce in the quarter's losers over the next quarter's first week, before costs. Indian mutual funds publish their portfolios every month, and stock futures cost about a third as much to trade as shares, so round 201 bought the futures of the month's N biggest losers among F&O shares at the close after each month's last file day, against a Nifty futures short of the same value, and sold them five file days later, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round201_plan.md`](docs/round201_plan.md)).

<!-- begin:round201 -->
| Futures bought | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|:---:|
| 10 | −5.1% | −2.2% | −1.21 | 1 of 5 | no |
| 20 | −3.7% | −0.8% | −1.25 | 0 of 5 | no |

Fit months July 2016 to December 2020: at each month's last F&O file day, the futures of the N shares that fell most over the month, bought at the next close and sold five file days later against a Nifty futures short, beyond the market with the fit-year beta. No setting qualified, so the test years were not run.
<!-- end:round201 -->

- **No monthly bounce among F&O shares.** Before costs the book lost 2.2% and 0.8% a year, up in at most 2 of 5 years. Whatever round 200 found at quarter turns does not show up every month among the larger F&O shares in 2016 to 2020. The idea counts as a test.

## Round 202: the quarter's losers, held for two weeks or a month

Round 200's quarter-turn bounce paid before costs but each quarter's share trades took half of it. Each event pays the same costs however long it is held, so round 202 held round 200's 20 picks for 10 or 21 trading days, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round202_plan.md`](docs/round202_plan.md)).

<!-- begin:round202 -->
| Held for | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|:---:|
| 10 days | 0.6% | 2.6% | 0.25 | 7 of 11 | no |
| 21 days | −5.6% | −3.4% | −1.35 | 4 of 11 | no |

Fit years 2010 to 2020: at each quarter's last month end, the 20 shares among the 200 most traded that fell most over the quarter, bought at the next close against a Nifty futures short and sold 10 or 21 share-file days later, flat between, beyond the market with the fit-year beta. No setting qualified, so the test years were not run.
<!-- end:round202 -->

- **The bounce lasts about a week, then reverses.** Before costs the book made 2.6% a year held 10 days and lost 3.4% held 21, against 4.6% held 5 in round 200. After the first week the quarter's losers went back to losing, as round 184's tax-year losers did over April. The idea counts as a test.

## Round 203: the quarter's losers among all liquid NSE shares, over the next quarter's first week

Ng and Wang (2004) find the quarter-turn bounce largest among smaller losers. Round 203 ran round 200's rule over every NSE share trading at least Rs 50 lakh a day (at least 348 shares at each fit quarter end, 684 at the median): buy the N that fell most over the quarter at the next close not locked at the upper limit, hold 5 file days, sell at the first close not locked at the lower limit, against a Nifty futures short, in round 186's equal-weighted book, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round203_plan.md`](docs/round203_plan.md)).

<!-- begin:round203 -->
| Shares bought | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|:---:|
| 20 | −27.5% | −24.7% | −3.26 | 2 of 11 | no |
| 40 | −32.2% | −29.2% | −3.18 | 2 of 11 | no |

Fit years 2010 to 2020: at each quarter's last share-file day, the N NSE shares trading at least Rs 50 lakh a day that fell most over the quarter, bought at the next unlocked close against a Nifty futures short and sold 5 file days later, equal weights, beyond the market with the fit-year beta. No setting qualified, so the test years were not run.
<!-- end:round203 -->

- **The bounce belongs to the large shares only.** The yearly figures are large because the book sums daily averages over a few days a quarter, but the sign is clear: outside the 200 most traded, the quarter's worst losers went on falling in the next quarter's first week, before costs as well. Round 186 also found smaller shares' short-term moves behaving unlike the large shares'. The idea counts as a test.

## Round 204: timing the Nifty with foreign investors' daily bond flows

Foreign money comes into Indian bonds when investors abroad expect the rupee to hold and rates to fall, conditions that also favour Indian shares, and bond flows depend less on the stock market's own recent moves than equity flows do. Round 204 summed foreign investors' daily net debt purchases from NSDL's pages (all debt categories, each day's figure used from the next reporting day's close) over the last 20 reporting days, and held the Nifty future while that sum was above its median of the previous 250, flat or short otherwise, read every 20 trading days, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round204_plan.md`](docs/round204_plan.md)).

<!-- begin:round204 -->
| Low flows | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | 2.3% | 2.8% | 0.88 | 7 of 10 | 0.28 | no |
| short | 4.4% | 5.5% | 0.84 | 5 of 10 | −0.43 | no |

Fit years January 2011 to December 2020: long Nifty futures while the 20-day sum of FPI daily debt flows is above the median of the previous 250, flat or short otherwise, read every 20 trading days and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000170.
<!-- end:round204 -->

- **Bond inflows did not lead the Nifty.** Before costs the two settings made 2.8% and 5.5% a year, up in 7 of 10 years, with a t near 1. Like the equity flows of rounds 183, 190 and 191, foreign bond flows told little about where Indian shares went next. The idea counts as a test.

## Round 205: timing the Nifty with foreign buying of new issues

Heavy issuance of new shares marks times when investors pay up for equity and predicts lower market returns (Baker and Wurgler 2000). NSDL's daily pages split foreign equity purchases into the stock exchanges and the primary market (IPOs, follow-on offers, placements). Round 205 summed the primary-market figures over the last 60 reporting days and held the Nifty future while that sum was at or below its median of the previous 500, flat or short when above, read every 20 trading days, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round205_plan.md`](docs/round205_plan.md)).

<!-- begin:round205 -->
| Heavy buying | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | 3.6% | 4.1% | 1.80 | 7 of 9 | 0.37 | no |
| short | 7.1% | 8.3% | 1.74 | 7 of 9 | −0.26 | no |

Fit years January 2011 to December 2020: long Nifty futures while the 60-day sum of FPI primary-market equity buying is at or below the median of the previous 500, flat or short otherwise, read every 20 trading days and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000169.
<!-- end:round205 -->

- **The sign was the one the papers predict, and the t fell short.** Before costs the two settings made 4.1% and 8.3% a year (t 2.04), and after costs 3.6% and 7.1% (t 1.80 and 1.74), up in 7 of 9 fit years. The plan's bar of 2 holds, so nothing was frozen. The idea counts as a test.

## Round 206: timing the Nifty with the number of new listings

Round 205's foreign buying of new issues pointed the way the issuance papers predict but fell short. The number of new listings is the measure Baker and Wurgler (2006) use. Round 206 counted, from NSE's daily share files from June 2012, company shares appearing in the EQ series under a symbol and ISIN never seen before (days with more than 10 were taken to be mass file changes and counted as zero), summed them over six months, and held the Nifty future while that sum was at or below its median of the previous 24 readings, flat or short otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round206_plan.md`](docs/round206_plan.md)).

<!-- begin:round206 -->
| Heavy | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | −2.4% | −1.9% | −0.66 | 2 of 6 | 0.50 | no |
| short | −4.9% | −3.8% | −0.67 | 2 of 6 | 0.00 | no |

Fit years January 2015 to December 2020: long Nifty futures while the count of new listings over the last 6 months is at or below the median of the 24 readings before, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000169.
<!-- end:round206 -->

- **Busy listing spells did not come before weak Nifty months.** Both settings lost before costs too and were up in 2 of 6 years. The count may also pick up demergers and shares moving up from NSE's small-company platform, so it is a rough measure of new issues; round 205's foreign primary-market buying stayed the closer of the two. The idea counts as a test.

## Round 207: timing the Nifty with the rupee's last month

Foreign investors judge Indian shares in dollars, so a firming rupee raises their returns and may draw more money in (Hau and Rey 2006). Round 207 read RBI's reference rate from NSDL's daily pages (each used from the next reporting day's close), measured the rupee's move over each month, and held the Nifty future after months when it firmed by more than its median of the previous 24, flat or short otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round207_plan.md`](docs/round207_plan.md)).

<!-- begin:round207 -->
| Soft rupee | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | 1.7% | 2.4% | 0.89 | 5 of 9 | 0.30 | no |
| short | 3.4% | 4.9% | 0.91 | 4 of 9 | −0.41 | no |

Fit years January 2012 to December 2020: long Nifty futures while the month's rupee firming is above the median of the 24 before, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000168.
<!-- end:round207 -->

- **The rupee told little about the Nifty's next month.** Before costs the two settings made 2.4% and 4.9% a year (t 1.29), up in 6 and 5 of 9 years, in line with round 86's dollar index and round 159's rupee exposures. The idea counts as a test.

## Round 208: timing the Nifty with implied correlation

Index options are dear because they pay off when stocks start to move together (Driessen, Maenhout and Vilkov 2009), and the correlation that index and stock options imply has predicted the market's later returns (Buss, Schönleber and Vilkov 2019). Round 208 meant to read that correlation each day from the Nifty's at-the-money implied volatility and those of the 50 stock futures with the largest open interest by value (weighted by it, since point-in-time Nifty weights are not available here), and hold the Nifty future while it was above its median of the previous 120 days, short below, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round208_plan.md`](docs/round208_plan.md)).

<!-- begin:round208 -->
| Fit days with a reading | Needed | Median implied correlation | 10th to 90th percentile |
|---:|---:|---:|---:|
| 89.9% | 90% | 0.16 | 0.10 to 0.29 |

Data check on the fit days (January 2017 to December 2020). 95 of the 99 days without a reading are days on round 77's Nifty calendar with no F&O file in `data/nsefo/`, so the share fell just short of 90% and nothing was fitted or tested; the bar would have been p below 0.000168.
<!-- end:round208 -->

- **The reading itself looked low but usable.** With open-interest weights the implied correlation had a median of 0.16, below the levels the papers report for US indexes; one possible reason, not checked here, is that the weights stand in for the index's. Round 209 carries the last reading over the days with no file. The idea counts as a test.

## Round 209: implied correlation, carried over days with no file

Round 208 stopped at its data check because 95 days on the Nifty calendar have no F&O file here. Round 209 ran the same implied-correlation rule (the Nifty's at-the-money volatility against its 50 largest stock futures' by open interest value; long the Nifty future above the 120-day median, short below, read every 5 or 20 days) with each day lacking a file taking the last reading of the 5 days before, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round209_plan.md`](docs/round209_plan.md)).

<!-- begin:round209 -->
| Every (days) | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 5 | −16.0% | −14.1% | −2.75 | 1 of 4 | 0.65 | no |
| 20 | −8.0% | −6.7% | −1.27 | 0 of 4 | 0.28 | no |

Fit years January 2017 to December 2020: long Nifty futures while round 208's implied correlation (carried over days with no F&O file) is above its 120-day median, short below, read every H days and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000167.
<!-- end:round209 -->

- **High implied correlation came before weak weeks, not strong ones.** Read every 5 days the rule lost before costs too (−14.1% a year, t −2.41), up only in 2019. Turning it round would short the Nifty when correlation is high and carry a beta near −0.65, the kind of fit that rounds 143, 156, 166, 181 and 194 saw fail on 2021 to 2026, so it is not run here. The idea counts as a test.

## Round 210: selling stock futures after equity-raising news

Firms that issue new shares have tended to do worse afterwards (Loughran and Ritter 1995), and Indian studies of QIPs and rights issues report falls around and after the announcement. Round 210 read equity-raising news from GDELT's web addresses (QIP, rights or preferential issue, institutional placement, or raising equity, with no word of bonds or debentures) and, at each monthly expiry, sold in equal rupees the stock futures of companies with such news in the last 30 or 60 days, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round210_plan.md`](docs/round210_plan.md)).

<!-- begin:round210 -->
| Years | Beyond the market a year | Newey-West t | p (bootstrap) | Years up |
|---|---:|---:|---:|---:|
| Fit, 2016-07 to 2020-12 | 12.0% (before costs 13.9%) | 2.14 | | 4 of 5 |
| Test, 2021-01 to 2026-11 | 2.8% (1.5 times costs 2.0%) | 0.45 | 0.330 | 4 of 6 |

The 60-day window qualified on the fit years (the 30-day window failed the data check) and was frozen with its beta of −1.26. On the test years it earned 2.8% a year beyond the market with p 0.33, far from the bar of 0.000167. It fails.
<!-- end:round210 -->

- **Another fit lean that did not last.** The fit's edge was 13.9% a year before costs (t 2.48), on a short book with a beta of −1.26; on the test years the issuers did no worse than the market after their news. This is the sixth fit-qualifier here that leaned against the market and then failed (after rounds 143, 156, 166, 181 and 194). The idea counts as a test.

## Round 211: timing the Nifty with the tone of all quarterly-results news

Kothari, Lewellen and Warner (2006) found that good aggregate earnings news is not followed by a rising market; if anything the market falls, as discount rates rise with earnings. Round 211 read, at each month's end, the article-weighted GDELT tone of every company's quarterly-results news over the last 90 days (round 144's file), and held the Nifty future after months when that tone was at or below the median of the previous 12, flat or short after good-news months, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round211_plan.md`](docs/round211_plan.md)).

<!-- begin:round211 -->
| Good news | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | 7.6% | 8.4% | 2.02 | 4 of 4 | 0.27 | yes |
| short | 15.5% | 16.7% | 2.05 | 4 of 4 | −0.46 | yes |

Fit years July 2017 to December 2020. Both settings qualified; the short one had the higher Sharpe and was frozen with its beta of −0.46. On January 2021 to November 2026 it earned 1.9% a year beyond the market (Sharpe 0.12, p 0.35, bootstrap p 0.37), up in 4 of 6 years, far from the bar of 0.000166. It fails.
<!-- end:round211 -->

- **The fit's edge came with a lean against the market.** Before costs the frozen short setting made 16.7% a year on the fit (t 2.21). The test-year readings were summed in BigQuery rather than read from a per-company file; the rule and its words are round 144's. From 2021 good-news months were followed by about as much gain as the rest, and the rule is the seventh fit-qualifier here with a negative fit beta to fail its test. The idea counts as a test.

## Round 212: India against emerging markets, as a sign for the Nifty

Country indexes have shown relative momentum: those that beat other countries over a year have tended to keep doing so for some months (Richards 1997; Asness, Moskowitz and Pedersen 2013). Round 212 compared, at each month's end, the Nifty's dollar return over the twelve months before the current month with the EEM ETF's, and held the Nifty future while India was ahead, flat or short otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round212_plan.md`](docs/round212_plan.md)).

<!-- begin:round212 -->
| Otherwise | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | −5.8% | −5.2% | −2.29 | 4 of 12 | 0.50 | no |
| short | −11.5% | −10.3% | −2.24 | 4 of 12 | −0.00 | no |

Fit years January 2009 to December 2020: long Nifty futures while India's dollar return over the twelve months before the current month beat the EEM ETF's, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000166.
<!-- end:round212 -->

- **India's lead over other emerging markets tended to fade.** Before costs the short setting lost 10.3% a year, up in 4 of 12 years, with a beta of about zero: being long after India had lagged and short after it had led would have made money on these years. Round 213 tests that reversal. The idea counts as a test.

## Round 213: India against emerging markets, turned round

Round 212 found that India's lead over other emerging markets tended to fade on 2009 to 2020, with no lean on the market. Round 213 turned its rule round: long the Nifty future while India's dollar return over the twelve months before the current month trailed the EEM ETF's, flat or short otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round213_plan.md`](docs/round213_plan.md)). Chosen from round 212's fit, its fit is a check, not evidence.

<!-- begin:round213 -->
| Otherwise | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | 4.7% | 5.2% | 1.84 | 8 of 12 | 0.50 | no |
| short | 9.2% | 10.3% | 1.79 | 7 of 12 | 0.00 | no |

Fit years January 2009 to December 2020: long Nifty futures while India's dollar return over the twelve months before the current month trailed the EEM ETF's, flat or short otherwise, read at a month's last close and traded at the next close. Before costs both settings had a t of 2.02, but after costs neither reached 2, so nothing was tested; the bar would have been p below 0.000165.
<!-- end:round213 -->

- **The fade was real on these years but small.** The two settings were up in 8 and 7 of 12 years; the monthly switching and rolling cost 0.5 and 1.2 percentage points a year, enough to pull the t below 2. The idea counts as a test.

## Round 214: timing the Nifty with the US yield curve

A steep yield curve has come with higher expected stock returns, and a flat or inverted one has led US recessions (Campbell 1987; Fama and French 1989). Round 214 read, at each month's end, the US 10-year Treasury yield less the 13-week bill yield (the latest US closes before the NSE close), and held the Nifty future after months when that spread was above its median of the previous 24, flat or short otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round214_plan.md`](docs/round214_plan.md)).

<!-- begin:round214 -->
| Otherwise | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | 4.1% | 4.4% | 1.19 | 7 of 11 | 0.35 | no |
| short | 7.7% | 8.8% | 1.11 | 5 of 11 | −0.31 | no |

Fit years January 2010 to December 2020: long Nifty futures after months when the US 10-year yield less the 13-week bill yield was above its median of the previous 24 months, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000164.
<!-- end:round214 -->

- **A weak and uneven sign.** Before costs the settings made 4.4% and 8.8% a year (t 1.27), and the spread sat above its two-year median in only 28% of fit months, as the US curve flattened over the decade. The idea counts as a test.

## Round 215: timing the Nifty with the copper-to-gold ratio

The ratio of copper's price to gold's rises when the world expects growth and falls when it seeks safety, and industrial metals' moves have been found to lead stock returns (Jacobsen, Marshall and Visaltanachoti 2019). Round 215 read the ratio at each month's end (the latest US closes before the NSE close) and held the Nifty future after it had risen over the last three months, flat or short otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round215_plan.md`](docs/round215_plan.md)).

<!-- begin:round215 -->
| Otherwise | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | 2.4% | 3.0% | 0.98 | 6 of 12 | 0.51 | no |
| short | 4.7% | 5.9% | 0.96 | 6 of 12 | 0.03 | no |

Fit years January 2009 to December 2020: long Nifty futures after months when copper's price over gold's rose over the last three months, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000164.
<!-- end:round215 -->

- **No lead from metals.** Before costs the settings made 3.0% and 5.9% a year (t 1.22), up in 7 and 6 of 12 years. The idea counts as a test.

## Round 216: timing the Nifty with US credit

Credit spreads carry news about the economy and investors' appetite for risk, and the excess bond premium has predicted activity and stock returns (Gilchrist and Zakrajšek 2012). Round 216 read, at each month's end, the high-yield bond ETF's dividend-adjusted price over the Treasury ETF's (the latest US closes before the NSE close), and held the Nifty future after it had risen over the last three months, flat or short otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round216_plan.md`](docs/round216_plan.md)).

<!-- begin:round216 -->
| Otherwise | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | 2.1% | 2.8% | 0.89 | 7 of 12 | 0.53 | no |
| short | 4.3% | 5.5% | 0.94 | 7 of 12 | 0.07 | no |

Fit years January 2009 to December 2020: long Nifty futures after months when high-yield bonds (HYG) beat Treasuries (IEF) over the last three months, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000163.
<!-- end:round216 -->

- **No lead from US credit.** Before costs the settings made 2.8% and 5.5% a year (t 1.20), up in 8 of 12 years, about as weak as rounds 214's yield curve and 215's metals. The idea counts as a test.

## Round 217: selling stock futures after news of a top officer or director leaving

Sudden departures of chief executives and finance chiefs have been followed by falling prices (Warner, Watts and Wruck 1988; Denis and Denis 1995), and in India several exits of independent directors and auditors came before trouble with a company's accounts. Round 217 read such departures from GDELT's web addresses (resign, quits or steps down, with a chief executive, finance chief, chairman, director or auditor named, and no word of a regulator, court or government) and, at each monthly expiry, sold in equal rupees the stock futures of companies with such news in the last 30 or 60 days, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round217_plan.md`](docs/round217_plan.md)).

<!-- begin:round217 -->
| Window | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 60 days | 11.4% | 13.3% | 1.12 | 2 of 5 | −1.01 | no |

Fit on expiries July 2016 to December 2020 (the 30-day window failed the data check). Nothing qualified, so nothing was tested; the bar would have been p below 0.000163.
<!-- end:round217 -->

- **Uneven from year to year.** Before costs the short book made 13.3% a year (t 1.31) but was up in only 3 of 5 years. Many of the articles came from a few long boardroom disputes (Tata Sons in 2016, Infosys in 2017, Jet Airways in 2019); one possible reason for the unevenness, not checked here, is that those few stories weigh heavily. The idea counts as a test.

## Round 218: selling stock futures after news of capacity expansion

Firms that raise their capital investment sharply have gone on to do worse than other firms (Titman, Wei and Xie 2004; Cooper, Gulen and Schill 2008). Round 218 read capacity-expansion news from GDELT's web addresses (capex, a capacity addition, or a new plant, factory, facility or unit, with no word of a shutdown, fire, strike, court or penalty) and, at each monthly expiry, sold in equal rupees the stock futures of companies with such news in the last 30 or 60 days, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round218_plan.md`](docs/round218_plan.md)). To keep BigQuery's answer small, it returned, for each fit expiry, the flagged companies and the age of each one's latest article; that gives the same book as the per-day file the plan describes.

<!-- begin:round218 -->
| Window | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 30 days | 14.0% | 16.0% | 1.30 | 2 of 5 | −1.29 | no |
| 60 days | 7.6% | 9.5% | 0.99 | 3 of 5 | −1.24 | no |

Fit on expiries July 2016 to December 2020. Nothing qualified, so nothing was tested; the bar would have been p below 0.000162.
<!-- end:round218 -->

- **The short book mostly tracked its market lean.** Before costs the 30-day window made 16.0% a year (t 1.48), up in 4 of 5 years, with a beta of −1.29; carmakers, Tata Steel, Reliance and BPCL were among the companies flagged most often. The idea counts as a test.

## Round 219: the skew premium in Nifty options

Out-of-the-money index puts cost more, in implied volatility, than calls the same distance out, and selling that skew has earned a premium in the S&P 500 (Kozhan, Neuberger and Schneider 2013). Round 219 sold, at the close after each monthly expiry, the next monthly Nifty put nearest the index less 3% or 5% and bought the call nearest the index plus the same, held to expiry with round 7's prices, costs and settlement, and judged the result beyond the market with the fit beta, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round219_plan.md`](docs/round219_plan.md)).

<!-- begin:round219 -->
| Wings | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 3% | 2.2% | 2.6% | 1.75 | 10 of 12 | 0.61 | no |
| 5% | 2.1% | 2.4% | 1.33 | 8 of 12 | 0.42 | no |

Fit on monthly expiries from January 2009 to December 2020: sell the Nifty put nearest the index less x and buy the call nearest the index plus x at the close after each expiry, held to expiry, per rupee of notional, beyond the market with the fit beta. Nothing qualified, so nothing was tested; the bar would have been p below 0.000162.
<!-- end:round219 -->

- **A steady but small premium.** Before costs the 3% wings made 2.6% a year beyond the market (t 2.04), up in 10 of 12 years; the costs of two option legs a month took about 0.4 percentage points and the t below 2. Most of the raw return (6.8% a year) was the position's lean on the index (beta 0.61). The idea counts as a test.

## Round 220: selling the front of the Nifty volatility curve

Short-dated index variance has been dearer, against what is later realised, than longer-dated variance (Eraker and Wu 2017; Johnson 2017), so a calendar spread that sells near options and buys later ones collects the difference with less exposure to a jump in volatility. Round 220 meant to sell, at the close after each monthly expiry, the next monthly at-the-money Nifty straddle and buy one or half a straddle at the same strike on the following expiry, selling the long leg back at the close after the near expiry, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round220_plan.md`](docs/round220_plan.md)).

<!-- begin:round220 -->
| Fit months | Months with all four prices | Needed |
|---:|---:|---:|
| 144 | 69.4% | 90% |

Data check on monthly expiries from January 2009 to December 2020 (the same for both settings). In 42 of the 44 months without all four prices, the following month's call or put at the near straddle's strike did not trade on the entry day, so nothing was fitted or tested; the bar would have been p below 0.000161.
<!-- end:round220 -->

Round 220 stopped at its data check before any return was computed. Round 221 runs the same spread with the following month's straddle at its own at-the-money strike, which trades far more often.

## Round 221: the Nifty calendar spread, each leg at its own at-the-money strike

Round 220 stopped at its data check because the following month's options at the near straddle's strike often did not trade. Round 221 ran the same calendar spread with the following month's straddle at its own at-the-money strike: at the close after each monthly expiry, sell the next monthly at-the-money Nifty straddle (settled at expiry) and buy one or half a straddle on the following expiry, sold back at the close after the near expiry, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round221_plan.md`](docs/round221_plan.md)).

<!-- begin:round221 -->
| Long leg | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 1 straddle | −5.0% | −2.4% | −3.59 | 2 of 12 | 0.04 | no |
| 0.5 straddle | −4.4% | −2.8% | −2.47 | 3 of 12 | 0.03 | no |

Fit on monthly expiries from January 2009 to December 2020: sell the near at-the-money Nifty straddle at the close after each expiry, settled at expiry, and buy one or half a straddle on the following expiry at its own at-the-money strike, sold at the close after the near expiry; per rupee of notional, beyond the market with the fit beta. Nothing qualified, so nothing was tested; the bar would have been p below 0.000161.
<!-- end:round221 -->

- **The later month's options lost more than the near month's earned.** Before costs the spread lost 2.4% and 2.8% a year, up in only 3 of 12 years; the four option legs a month and the long leg's exit before its expiry added 1.6 to 2.6 percentage points of costs a year. On these years the near-month premium was not larger than the next month's by enough to pay for the hedge. The idea counts as a test.

## Round 222: prospect theory value in stock futures

Barberis, Mukherjee and Wang (2016) scored stocks by how a prospect-theory investor, loss-averse and overweighting rare outcomes, would value their past five years of monthly returns, and found that stocks with high prospect theory value earn less afterwards in the US and most other markets; Yadav and Dixit (2024) found the measure informative in India too. Round 222 scored each share at each monthly expiry by that value over its 60 whole calendar months before (Tversky and Kahneman's 1992 parameters), and on round 10's book sold the highest and bought the lowest, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round222_plan.md`](docs/round222_plan.md)).

<!-- begin:round222 -->
| Idea | Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| 312. Prospect theory value | 10 | −21.7% | −17.9% | −1.33 | 1 of 5 | no |
| 312. Prospect theory value | 20 | −25.7% | −21.8% | −2.35 | 1 of 5 | no |

Fit years: monthly stock expiries July 2016 to December 2020, beyond the market as round 10 measures it, with signals read at an expiry day's close and traded at the next day's close (docs/METHOD.md rule 1). A setting qualifies with a Newey-West t of at least 2, more than half its years up and at most 10% of months skipped. Nothing qualified, so nothing was tested; the bar would have been p below 0.000160.
<!-- end:round222 -->

- **Low-PTV shares kept losing.** Before costs the book lost 17.9% and 21.8% a year, with a beta near one: the shares it bought, with poor and volatile pasts, moved more than the market and did worse, as round 69's long-term losers had. Turning it round would carry a beta near −0.9, the lean that has failed every time here, so it is not run. The idea counts as a test.

## Round 223: the Nifty skew premium, three months at a time

Round 219's skew trade made 2.6% a year beyond the market before costs on 2009 to 2020 (t 2.04) but its monthly option legs cost enough to keep it from qualifying. Round 223 traded the same skew four times a year: at the close after each March, June, September and December expiry, sell the Nifty put nearest the index less 3%, 5% or 7% and buy the call nearest the index plus the same on the expiry three months later, held to expiry, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round223_plan.md`](docs/round223_plan.md)). Chosen from round 219's fit, its fit is a check, not evidence.

<!-- begin:round223 -->
| Wings | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 3% | 0.3% | 0.6% | 0.30 | 7 of 12 | 0.85 | no |
| 5% | 0.7% | 0.9% | 0.50 | 8 of 12 | 0.72 | no |
| 7% | 0.2% | 0.4% | 0.14 | 7 of 12 | 0.63 | no |

Fit on quarters ending March 2009 to December 2020: at the close after each March, June, September and December expiry, sell the Nifty put nearest the index less x and buy the call nearest the index plus x on the expiry three months later, held to expiry, per rupee of notional, beyond the market with the fit beta; each quarter's return is booked in its last month. Nothing qualified, so nothing was tested; the bar would have been p below 0.000160.
<!-- end:round223 -->

- **The premium sat in the near month.** Before costs the quarterly trades made only 0.4% to 0.9% a year beyond the market; one possible reason, not checked here, is that the skew in three-month Nifty options is priced closer to what later happens than the skew in one-month options. The idea counts as a test.

## Round 224: the skew premium in Bank Nifty options

Round 219's skew trade on the Nifty made 2.6% a year beyond the market before costs on 2009 to 2020 but did not qualify after costs. Round 224 ran the same rule on Bank Nifty options, the most traded in India: on round 7's entry days, sell the next monthly Bank Nifty put nearest the index less 3% or 5% and buy the call nearest the index plus the same, held to expiry and settled against the Bank Nifty's close, with round 7's costs, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round224_plan.md`](docs/round224_plan.md)). Chosen from round 219's fit, its fit is a check, not evidence.

<!-- begin:round224 -->
| Wings | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 3% | 2.9% | 3.4% | 1.66 | 9 of 12 | 0.76 | no |
| 5% | 2.6% | 3.0% | 1.27 | 9 of 12 | 0.61 | no |

Fit on monthly expiries from January 2009 to December 2020: sell the Bank Nifty put nearest the index less x and buy the call nearest the index plus x at the close after each Nifty expiry, held to the Bank Nifty's monthly expiry, per rupee of notional, beyond the Bank Nifty with the fit beta. Nothing qualified, so nothing was tested; the bar would have been p below 0.000159.
<!-- end:round224 -->

- **The same small premium.** Before costs the 3% wings made 3.4% a year beyond the Bank Nifty (t 1.91). Even had it qualified, a premium of this size would need a Sharpe ratio near 1.5 on the six test years to clear a bar of 0.000159, about three times what it showed on the fit. The idea counts as a test.

## Round 225: buying stock futures in the month their results are due

Shares tend to earn more in the months they are expected to report results (Frazzini and Lamont 2007; Barber, De George, Lehavy and Trueman 2013 found it in most of 20 countries). Indian companies report every quarter on a regular calendar. Round 225 took each share's busiest day of GDELT results news in each quarter as its results day, predicted the next result a year or a quarter later, and at each monthly expiry bought in equal rupees the stock futures of shares with a result due before the next expiry, from the next close, judged beyond the market; a month with fewer than 3 such shares held nothing, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round225_plan.md`](docs/round225_plan.md)).

<!-- begin:round225 -->
| Predicted from | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| a year earlier | 3.5% | 4.8% | 0.47 | 2 of 4 | 0.49 | no |
| a quarter earlier | 2.4% | 3.7% | 0.30 | 2 of 4 | 0.54 | no |

Fit on expiries April 2017 to December 2020: buy, in equal rupees, the stock futures of shares whose results are due before the next expiry, judged beyond the market with the fit beta. Nothing qualified, so nothing was tested; the bar would have been p below 0.000159.
<!-- end:round225 -->

- **Too weak to tell from noise.** The book held about 21 shares in most months and nothing in 13 or 14 of the 45 fit months, when few results were due. Its 3.5% a year came with a Sharpe ratio of 0.25 on the fit years, far from what a bar of 0.000159 needs.

## Round 226: the Nifty and Bank Nifty skew premiums held together

Rounds 219 and 224 each fell just short of qualifying on the fit years with the same trade, on the Nifty and on the Bank Nifty. Round 226 held half a rupee of notional in each, with the same wings, each half judged beyond its own index with its own fit-year beta, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round226_plan.md`](docs/round226_plan.md)). Chosen from those two rounds' fits, it counts as a test and its fit is a check, not evidence.

<!-- begin:round226 -->
| Wings | Beyond the markets a year | Before costs | Newey-West t | Years up | Betas (Nifty, Bank Nifty) | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 3% | 2.5% | 3.0% | 1.81 | 9 of 12 | 0.61, 0.76 | no |
| 5% | 2.4% | 2.7% | 1.39 | 9 of 12 | 0.42, 0.61 | no |

Fit on monthly expiries from January 2009 to December 2020: half a rupee of notional in round 219's Nifty trade and half in round 224's Bank Nifty trade (put x below sold, call x above bought), each beyond its own index with its own fit beta. Nothing qualified, so nothing was tested; the bar would have been p below 0.000158.
<!-- end:round226 -->

- **The two halves move together.** Holding both lifted the t value only from 1.75 and 1.66 to 1.81, so the Nifty and Bank Nifty trades carry mostly the same risk and averaging them removes little noise.

## Round 227: following foreign investors into sectors

Foreign investors' flows into emerging markets persist and have predicted those markets' returns (Froot, O'Connell and Seasholes 2001). NSDL reports their net investment in each sector every fortnight. Round 227 planned to score round 6's eight sector indices by the last one or three fortnights of foreign net buying over the sector's foreign holdings and to hold the top two or three against Nifty futures, using each report only 15 days after its fortnight ended, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round227_plan.md`](docs/round227_plan.md)).

<!-- begin:round227 -->
| Fortnights, February 2012 to December 2020 | Pages listed by NSDL | Pages with all eight sectors | Share | Needed |
|---:|---:|---:|---:|---:|
| 214 | 184 | 183 | 85.5% | 90% |

NSDL lists no page for the fortnights from April to November 2014 and from April to September 2015, so the data check failed and nothing was fitted or tested; the bar would have been p below 0.000158.
<!-- end:round227 -->

- **The gap is in NSDL's own list.** Asking for an unlisted fortnight's page returns NSDL's error page, so the missing reports are not on the site. Every listed page from 2012 to 2020 but one could be read.

## Round 228: following foreign investors into sectors, 2016 to 2020

Round 227 failed its data check only because NSDL lists no sector report for much of 2014 and 2015. Round 228 ran the same rule on January 2016 to December 2020, where 118 of 120 fortnights have a report: hold the two or three of round 6's sector indices with the most foreign net buying over the last one or three reports, as a share of foreign holdings, against Nifty futures, each report used 15 days after its fortnight ended, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round228_plan.md`](docs/round228_plan.md)). It was chosen after round 227's data check, not after any return, so it is a new idea.

<!-- begin:round228 -->
| Reports, sectors | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 1, 2 | −2.8% | 2.6% | −0.49 | 2 of 5 | −0.04 | no |
| 1, 3 | −4.6% | −0.2% | −1.03 | 2 of 5 | −0.02 | no |
| 3, 2 | −5.7% | −2.7% | −1.21 | 2 of 5 | −0.17 | no |
| 3, 3 | −2.1% | 0.6% | −0.44 | 2 of 5 | −0.01 | no |

Fit on January 2016 to December 2020: hold the k sectors with the most foreign net buying over the last F NSDL reports, against Nifty futures, beyond the Nifty with the fit beta. Nothing qualified, so nothing was tested; the bar would have been p below 0.000157.
<!-- end:round228 -->

- **No sign that foreign buying in a sector carries on into prices.** Before costs the four settings made between −2.7% and 2.6% a year, and trading every fortnight cost about 4 to 5 percentage points a year.

## Round 229: three fit-year near misses held together

Rounds 213, 219 and 224 each came close to qualifying on 2009 to 2020 and were never tested. Round 229 held all three in one book, as round 62 did with four weak edges: round 213's Nifty future held when India's twelve-month dollar return trailed the emerging-market ETF's (flat otherwise), and the Nifty and Bank Nifty trades that sell the put 3% below and buy the call 3% above, each judged beyond its own market with its own fit-year beta and weighted by the inverse of its fit-year volatility, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round229_plan.md`](docs/round229_plan.md)). Chosen from those rounds' fits, it counts as a test and its fit is a check, not evidence.

<!-- begin:round229 -->
| Years | Beyond the markets a year | Newey-West t | p (bootstrap) | Years up |
|---|---:|---:|---:|---:|
| Fit, 2009-01 to 2020-12 | 2.9% (before costs 3.4%) | 2.13 | | 9 of 12 |
| Test, 2021-01 to 2026-11 | 1.9% (1.5 times costs 1.7%) | 1.23 | 0.132 | 6 of 6 |

Weights from fit-year volatility: round 213's Nifty timing 20%, round 219's Nifty skew trade 44%, round 224's Bank Nifty skew trade 36%, each beyond its own market with its own fit beta. On the test years the book earned 1.9% a year with p 0.11, far from the bar of 0.000157. It fails.
<!-- end:round229 -->

- **Small and steady, not strong enough.** The test-year book made money in every year with a Sharpe ratio of 0.47, about half its fit-year 0.70. A bar of 0.000157 on six years needs a Sharpe ratio of about 1.5.
- **The three sleeves' test years have now been seen.** Any later rule built from them can only go to a paper record (METHOD rule 3).

## Round 230: timing the Nifty with foreign investors' bond buying

The NSDL pages that rounds 183 to 191 read for foreign investors' equity flows also give their daily net investment in Indian debt. Round 230 summed it over each month's reporting dates before the month's last trading day and held the Nifty future from the next close while that sum was above the median of the previous 24 months, flat or short otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round230_plan.md`](docs/round230_plan.md)). The idea, that foreign bond buying comes with easier conditions for Indian shares, was this project's own reasoning.

<!-- begin:round230 -->
| Otherwise | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | −2.6% | −2.0% | −0.85 | 4 of 9 | 0.49 | no |
| short | −5.2% | −3.9% | −0.85 | 4 of 9 | −0.03 | no |

Fit years January 2012 to December 2020: long Nifty futures after months when foreign investors' net buying of Indian debt was above its median of the previous 24 months, flat or short otherwise, read at a month's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000156.
<!-- end:round230 -->

- **No link in the fit years.** Before costs the rule still lost 2.0% a year flat and 3.9% short, and it was up in only 4 of 9 years.

## Round 231: Wikipedia views of Indian companies before Nifty moves

Moat and others (2013) found that weeks with more views of the Dow Jones companies' Wikipedia pages than in the weeks before tended to come before falls in the Dow. Round 231 summed the English Wikipedia views of round 96's F&O company pages over the 7 UTC days before each week's last trading day, shorted the Nifty future from the next close when that sum was above its mean of the previous 3 or 6 weeks and held it long otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round231_plan.md`](docs/round231_plan.md)).

<!-- begin:round231 -->
| Weeks before | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 3 | 4.2% | 6.9% | 0.66 | 3 of 5 | −0.12 | no |
| 6 | 9.4% | 11.9% | 1.45 | 4 of 5 | −0.21 | no |

Fit years June 2016 to December 2020: short Nifty futures after weeks when English Wikipedia views of the F&O companies' pages were above their mean of the previous weeks, long otherwise, read at a week's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000156.
<!-- end:round231 -->

- **Partly a lean against the market.** Before costs the 6-week setting made 11.9% a year (t 1.81), but it was short in 58% of weeks and its beta was −0.21, the kind of lean that has not lasted in this project's tests. The page views also stop at 2020 here, so a test would have needed a new pull of about $30 from BigQuery.

## Round 232: the Nifty in results season

Savor and Wilson (2016) found that the US market earns more in months when many firms report results. Indian companies must report within 45 days of each quarter's end (60 for the year), so most report in January, February, April, May, July, August, October and November. Round 232 held the Nifty future through those months and was flat or short in the other four, the sign read at each month's last close and traded at the next, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round232_plan.md`](docs/round232_plan.md)). Chosen after round 225's fit on single shares, it counts as a test.

<!-- begin:round232 -->
| Otherwise | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| flat | −2.7% | −1.8% | −0.93 | 4 of 12 | 0.67 | no |
| short | −5.2% | −3.5% | −0.87 | 4 of 12 | 0.34 | no |

Fit years January 2009 to December 2020: long Nifty futures in results-season months (January, February, April, May, July, August, October, November), flat or short in the other four, read at the month before's last close and traded at the next close. Nothing qualified, so nothing was tested; the bar would have been p below 0.000155.
<!-- end:round232 -->

- **No results-season premium in the Nifty on these years.** Before costs the rule still lost 1.8% a year flat and 3.5% short.

## Round 233: Wikipedia views of the Indian market's own pages before Nifty moves

Round 233 planned to apply round 231's weekly rule (short the Nifty future after weeks when Wikipedia views rose above their recent mean, long otherwise) to the English Wikipedia pages about the Indian market itself: the Nifty 50, the Sensex and India's two exchanges, under their present and past names, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round233_plan.md`](docs/round233_plan.md)). Chosen after round 231's fit, it counts as a test.

<!-- begin:round233 -->
Not run. BigQuery's dry run for the planned titles over May to December 2015 alone came to 316 GB (about $1.80), so the fit years would have cost about $15, about four times the plan's estimate, and the test years as much again. The round was stopped before any data was pulled; nothing was fitted or tested, and the idea counts as a test (the bar would have been p below 0.000155).
<!-- end:round233 -->

- **Why the cost was higher than planned.** BigQuery prices a query by the parts of each year's page-view table it reads, and a dozen titles still read far more of it than the plan assumed. The weekly signal had shown only a weak fit on company pages in round 231, so it was not worth about $30 for fit and test.

## Round 234: Indian metal shares after copper moves

Hong, Torous and Valkanov (2007) found that raw-material industries lead the market, as if investors are slow to see what one market's news means for another. Round 234 read COMEX copper's return over the last 1 or 3 months at each month's last NSE trading day (from closes dated before it) and, while it was positive, held round 6's Nifty Metal basket against a Nifty futures short from the next close, holding nothing otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round234_plan.md`](docs/round234_plan.md)).

<!-- begin:round234 -->
| Copper over (months) | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 1 | −6.7% | −4.9% | −1.32 | 4 of 12 | −0.21 | no |
| 3 | −3.0% | −1.8% | −0.67 | 4 of 12 | −0.20 | no |

Fit on January 2009 to December 2020: hold the Nifty Metal basket against a Nifty futures short after months when copper rose over the last L months, nothing otherwise, beyond the Nifty with the fit beta. Nothing qualified, so nothing was tested; the bar would have been p below 0.000154.
<!-- end:round234 -->

- **No lag to catch.** Before costs the rule still lost 4.9% and 1.8% a year. One possible reason, not checked here, is that Indian metal shares price copper's moves within the month they happen.

## Round 235: the Nifty Next 50 against the Nifty after foreign selling

Foreign investors hold more of India's largest companies than of the next tier. Round 235 summed their net equity buying through the exchanges over each month's NSDL reporting dates before the month's last trading day and, when that sum was below its median of the previous 24 months (or below zero), held round 6's Nifty Next 50 basket against a Nifty futures short from the next close, holding nothing otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round235_plan.md`](docs/round235_plan.md)). The idea was this project's own reasoning.

<!-- begin:round235 -->
| Foreign flow below | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| its 24-month median | −0.4% | 1.2% | −0.24 | 6 of 9 | −0.02 | no |
| zero | −2.5% | −1.1% | −1.88 | 3 of 9 | −0.03 | no |

Fit on January 2012 to December 2020: hold the Nifty Next 50 basket against a Nifty futures short after months of low foreign equity buying, nothing otherwise, beyond the Nifty with the fit beta. Nothing qualified, so nothing was tested; the bar would have been p below 0.000154.
<!-- end:round235 -->

- **No shelter in the next tier.** Before costs the median setting made 1.2% a year (t 0.77), and the zero setting lost 1.1%.

## Round 236: midcaps against the Nifty after fear

Smaller shares fall harder when fear rises and have tended to win back part of the fall afterwards. Round 236 read India VIX at each month's last trading day and, when it was above its median (or 75th percentile) of the previous 24 month-ends, held round 6's Nifty Midcap 50 basket against a Nifty futures short from the next close, holding nothing otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round236_plan.md`](docs/round236_plan.md)).

<!-- begin:round236 -->
| India VIX above | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| its 24-month median | 1.3% | 2.5% | 0.58 | 6 of 11 | 0.17 | no |
| its 24-month 75th percentile | 1.2% | 2.0% | 0.66 | 7 of 11 | 0.14 | no |

Fit on January 2010 to December 2020: hold the Nifty Midcap 50 basket against a Nifty futures short after months ending with India VIX high, nothing otherwise, beyond the Nifty with the fit beta. Nothing qualified, so nothing was tested; the bar would have been p below 0.000153.
<!-- end:round236 -->

- **A small payback, if any.** Before costs the rule made 2.5% and 2.0% a year (t about 1.1), up in 7 of 11 years, and costs took about a point of it.

## Round 237: Indian IT shares after Nasdaq moves

Rapach, Strauss and Zhou (2013) found that lagged US returns predict other markets. India's large IT firms sell mostly to US clients. Round 237 read the Nasdaq Composite's return over the last 1 or 3 months at each month's last NSE trading day (from closes dated before it) and, while it was positive, held round 6's Nifty IT basket against a Nifty futures short from the next close, holding nothing otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round237_plan.md`](docs/round237_plan.md)).

<!-- begin:round237 -->
| Nasdaq over (months) | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 1 | 6.4% | 8.2% | 1.25 | 8 of 12 | −0.23 | no |
| 3 | 9.6% | 10.7% | 1.87 | 7 of 12 | −0.30 | no |

Fit on January 2009 to December 2020: hold the Nifty IT basket against a Nifty futures short after months when the Nasdaq rose over the last L months, nothing otherwise, beyond the Nifty with the fit beta. Nothing qualified, so nothing was tested; the bar would have been p below 0.000153.
<!-- end:round237 -->

- **Mostly a lean against the market.** The rule held IT in 76% of months on the 3-month reading and carried a beta of −0.30, since IT shares move less than the Nifty; before costs it made 10.7% a year (t 2.10). Fits that lean against the market have not lasted in this project's tests.

## Round 238: Indian pharma shares after the rupee weakens

Indian drug makers earn much of their revenue in dollars. Round 238 read the dollar-rupee rate's change over the last 1 or 3 months at each month's last NSE trading day and, when the dollar had risen, held round 6's Nifty Pharma basket against a Nifty futures short from the next close, holding nothing otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round238_plan.md`](docs/round238_plan.md)). It was chosen after round 6's fit of the same rule for IT, so it counts as a test.

<!-- begin:round238 -->
| Dollar-rupee over (months) | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 1 | −1.4% | 0.4% | −0.31 | 6 of 12 | −0.44 | no |
| 3 | 4.3% | 5.6% | 0.86 | 5 of 12 | −0.54 | no |

Fit on January 2009 to December 2020: hold the Nifty Pharma basket against a Nifty futures short after the rupee weakened against the dollar over the last L months, nothing otherwise, beyond the Nifty with the fit beta. Nothing qualified, so nothing was tested; the bar would have been p below 0.000152.
<!-- end:round238 -->

- **No currency lag in pharma.** Before costs the 3-month setting made 5.6% a year (t 1.12) with a beta of −0.54. One possible reason, not checked here, is that it held a defensive sector when the market was weak.

## Round 239: Indian auto shares after oil falls

Driesprong, Jacobsen and Maat (2008) found that oil price changes predict stock returns a month later in many countries. India imports most of its oil, and car makers gain when fuel gets cheaper. Round 239 read Brent's return over the last 1 or 3 months at each month's last NSE trading day (from closes dated before it) and, while it was negative, held round 6's Nifty Auto basket against a Nifty futures short from the next close, holding nothing otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round239_plan.md`](docs/round239_plan.md)).

<!-- begin:round239 -->
| Brent over (months) | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 1 | −4.6% | −3.1% | −1.74 | 4 of 12 | 0.11 | no |
| 3 | −1.6% | −0.5% | −0.58 | 5 of 12 | 0.10 | no |

Fit on January 2009 to December 2020: hold the Nifty Auto basket against a Nifty futures short after months when Brent fell over the last L months, nothing otherwise, beyond the Nifty with the fit beta. Nothing qualified, so nothing was tested; the bar would have been p below 0.000152.
<!-- end:round239 -->

- **The sector-lag rules are done.** Rounds 234, 237, 238 and 239 tried four versions of a world price leading an Indian sector (copper and metals, the Nasdaq and IT, the rupee and pharma, oil and autos); none qualified, and the only one that came near leaned against the market.

## Round 240: FMCG shares against the Nifty after fear

Round 240 asked round 236's question of India's classic defensive sector: when India VIX ended a month above its median (or 75th percentile) of the previous 24 month-ends, it held round 6's Nifty FMCG basket against a Nifty futures short from the next close, holding nothing otherwise, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round240_plan.md`](docs/round240_plan.md)). Chosen after round 236's fit, it counts as a test.

<!-- begin:round240 -->
| India VIX above | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---|---:|---:|---:|---:|---:|:---:|
| its 24-month median | −0.2% | 0.8% | −0.09 | 6 of 11 | −0.34 | no |
| its 24-month 75th percentile | −2.3% | −1.6% | −1.27 | 4 of 11 | −0.31 | no |

Fit on January 2010 to December 2020: hold the Nifty FMCG basket against a Nifty futures short after months ending with India VIX high, nothing otherwise, beyond the Nifty with the fit beta. Nothing qualified, so nothing was tested; the bar would have been p below 0.000152.
<!-- end:round240 -->

- **No slow move to shelter.** Before costs it made 0.8% and −1.6% a year beyond the Nifty.

## Round 241: buying stock futures after news of a dividend increase

Prices have kept rising for months after firms start or raise their dividends (Michaely, Thaler and Womack 1995). Round 241 planned to buy, at each monthly expiry, the stock futures of companies with at least one GDELT article in the last 60 or 120 days whose web address reads as a dividend increase (dividend with hike, raise, increase, special, bumper, highest or record), from the next close to the next expiry, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round241_plan.md`](docs/round241_plan.md)).

<!-- begin:round241 -->
| Window | Fit periods | Median shares flagged | Periods with 3 or more | Needed |
|---:|---:|---:|---:|---:|
| 60 days | 54 | 2 | 44.4% | 90% |
| 120 days | 54 | 6 | 87.0% | 90% |

Data check on expiries July 2016 to December 2020. Too few F&O companies had news of a dividend increase in most months, so nothing was fitted or tested; the bar would have been p below 0.000151.
<!-- end:round241 -->

- **Too few companies, too lumpy.** The news names a median of 2 companies in a 60-day window and 6 in a 120-day window. One possible reason, not checked here, is that dividend news bunches around results season. The idea counts as a test.

## Round 242: dividend increase news, held for six months or a year

Round 241 failed its data check because too few companies had dividend-increase news within 120 days of most expiries. Michaely, Thaler and Womack (1995) measured the drift over a whole year, so round 242 ran the same rule with windows of 180 and 365 days, buying the flagged companies' stock futures in equal rupees from the close after each expiry, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round242_plan.md`](docs/round242_plan.md)). It was chosen after round 241's data check, not after any return, so it is a new idea.

<!-- begin:round242 -->
| Window | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 180 days | −5.2% | −3.3% | −0.91 | 1 of 5 | 1.00 | no |
| 365 days | −10.8% | −8.8% | −2.32 | 0 of 5 | 1.03 | no |

Fit on expiries July 2016 to December 2020: buy the stock futures of companies with dividend-increase news in the last W days. Nothing qualified, so nothing was tested; the bar would have been p below 0.000151.
<!-- end:round242 -->

- **Big payers lagged.** The flagged companies were mostly large, steady payers (Infosys, TCS, ONGC, Tata Steel and others), and on 2016 to 2020 they lagged the market after their news rather than drifting up. Before costs the 365-day setting still lost 8.8% a year.

## Round 243: selling stock futures after news of an acquisition

Studies of acquiring firms (Loughran and Vijh 1997, Rau and Vermaelen 1998, Moeller, Schlingemann and Stulz 2005) found that acquirers do worse than comparable firms for years after their deals. Round 243 sold, in equal rupees from the close after each expiry, the stock futures of F&O companies named in GDELT articles whose web address reads as an acquisition or takeover, with windows of 90 and 365 days, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round243_plan.md`](docs/round243_plan.md)). The idea comes from that literature, not from any test-year result, so it is a new idea.

<!-- begin:round243 -->
| Window | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 90 days | 6.7% | 8.6% | 1.40 | 3 of 5 | −1.21 | no |
| 365 days | 4.8% | 6.7% | 0.87 | 2 of 5 | −1.17 | no |

Fit on expiries July 2016 to December 2020: sell the stock futures of companies with acquisition news in the last W days. Nothing qualified, so nothing was tested; the bar would have been p below 0.000150.
<!-- end:round243 -->

- **A broad filter.** Acquisition words are common in Indian business news, so a typical expiry flagged about 49 companies for the 90-day window and about 78 for the 365-day window, a large part of the F&O list. The short book's beta was about −1.2, and before costs it made 8.6% and 6.7% a year (t 1.80 and 1.23), still short of the fit bar.

## Round 244: buying stock futures after news of a demerger

Cusatis, Miles and Woolridge (1993) and McConnell and Ovtchinnikov (2004) found that US parent companies beat comparable firms for up to three years after a spinoff. Round 244 bought, in equal rupees from the close after each expiry, the stock futures of F&O companies named in GDELT articles whose web address reads as a demerger or a business being hived off, with windows of 180 and 365 days, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round244_plan.md`](docs/round244_plan.md)). The idea comes from that literature, not from any test-year result, so it is a new idea.

<!-- begin:round244 -->
| Window | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 180 days | −4.2% | −2.3% | −0.57 | 2 of 5 | 1.17 | no |
| 365 days | −7.3% | −5.4% | −1.08 | 2 of 5 | 1.15 | no |

Fit on expiries July 2016 to December 2020: buy the stock futures of companies with demerger news in the last W days. Nothing qualified, so nothing was tested; the bar would have been p below 0.000150. Held shares with a period return below −25%: 17 for 180 days and 25 for 365 days, listed in `results/round244/fit.json`.
<!-- end:round244 -->

- **Indebted groups dominated the losses.** A typical expiry flagged about 12 companies for the 180-day window and about 21 for the 365-day window. Of the 17 and 25 holdings that lost more than 25% in a month, most were companies such as Reliance Communications, Reliance Capital, Jaiprakash Associates and Jet Airways in their debt troubles. One possible reason, not checked here, is that such groups talked of selling or hiving off businesses to raise money. Whether any of these losses is a demerger's record-day drop booked as a loss was not checked. Before costs the book still lost 2.3% and 5.4% a year.

## Round 245: selling stock futures after news of a default or insolvency

Campbell, Hilscher and Szilagyi (2008) found that shares of firms near failure earn low returns for months, and Dawkins, Bhattacharya and Bamber (2007) found shares keep falling after bankruptcy filings. Round 245 sold, in equal rupees from the close after each expiry, the stock futures of F&O companies named in GDELT articles whose web address reads as a default, an insolvency case or a bankruptcy, with windows of 90 and 365 days, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round245_plan.md`](docs/round245_plan.md)). The idea comes from that literature, not from any test-year result, so it is a new idea.

<!-- begin:round245 -->
| Window | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 90 days | 5.3% | 7.2% | 0.94 | 2 of 5 | −1.30 | no |
| 365 days | 6.6% | 8.5% | 1.13 | 2 of 5 | −1.20 | no |

Fit on expiries July 2016 to December 2020: sell the stock futures of companies with default or insolvency news in the last W days. Nothing qualified, so nothing was tested; the bar would have been p below 0.000149.
<!-- end:round245 -->

- **Lenders were flagged with debtors.** A typical expiry flagged about 27 companies for the 90-day window and about 48 for the 365-day window, many of them banks (Axis, ICICI, Punjab National, Syndicate, UCO and others), which the plan expected as lenders; the articles themselves were not read. The short book's beta was about −1.2 to −1.3, and before costs it made 7.2% and 8.5% a year (t 1.28 and 1.46), still short of the fit bar.

## Round 246: buying stock futures after news of a stock split or bonus issue

Ikenberry, Rankine and Stice (1996) and Desai and Jain (1997) found that US shares beat comparable firms by several percent in the year after a split is announced. Round 246 bought, in equal rupees from the close after each expiry, the stock futures of F&O companies named in GDELT articles whose web address reads as a stock split or a bonus issue, with windows of 180 and 365 days, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round246_plan.md`](docs/round246_plan.md)). Round 130 had planned the same purchase with 30- and 60-day windows and stopped at its data check because too few companies were flagged; round 246's plan missed that and wrongly said no round had used splits, and is corrected. Round 246 is round 130's idea over longer windows, chosen without seeing any return of round 130's rule, so it counts as one more test.

<!-- begin:round246 -->
| Window | Beyond the market a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 180 days | −2.7% | −0.8% | −0.49 | 1 of 5 | 0.91 | no |
| 365 days | −4.1% | −2.1% | −0.59 | 2 of 5 | 0.94 | no |

Fit on expiries July 2016 to December 2020: buy the stock futures of companies with stock split or bonus news in the last W days. Nothing qualified, so nothing was tested; the bar would have been p below 0.000149. Held shares with a period return below −25%: 6 for 180 days and 13 for 365 days, listed in `results/round246/fit.json`.
<!-- end:round246 -->

- **The flagged companies did not drift up.** A typical expiry flagged about 12 companies for the 180-day window and about 21 for the 365-day window, many of them large companies such as Infosys, Wipro, Reliance and Bajaj Auto. Of the 6 and 13 holdings that lost more than 25% in a month, most were known falls (Jet Airways in 2019, Punjab National Bank in February 2018, the March 2020 crash); whether any of them is a split day booked as a loss was not checked. Before costs the book still lost 0.8% and 2.1% a year.

## Round 247: selling index straddles across RBI policy days

Beber and Brandt (2006) found that index implied volatility rises before scheduled macroeconomic announcements and falls once they are out, so option buyers may pay more for a scheduled event than the move it brings. Round 247 sold round 105's delta-hedged at-the-money straddle on the Nifty or Bank Nifty at the close before each scheduled RBI policy announcement and bought it back at the close of the first trading day on or after it, leaving out the three off-cycle meetings called at short notice, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round247_plan.md`](docs/round247_plan.md)). The idea comes from that literature, not from any test-year result, so it is a new idea.

<!-- begin:round247 -->
| Index | A year after costs | Before costs | Newey-West t | Years up | Qualifies? |
|:---|---:|---:|---:|---:|:---:|
| Nifty | −0.3% | 0.0% | −0.98 | 2 of 5 | no |
| Bank Nifty | 0.3% | 0.6% | 0.40 | 4 of 5 | no |

Fit on July 2016 to December 2020 (25 scheduled RBI announcements): sell the nearest-expiry at-the-money straddle, delta-hedged, at the close before each announcement and buy it back at the close of the announcement day; months with no announcement count as zero. Nothing qualified, so nothing was tested; the bar would have been p below 0.000148.
<!-- end:round247 -->

- **The event was priced about right.** Before costs the trade made close to nothing (0.0% a year on the Nifty and 0.6% on Bank Nifty), so with four option trades per announcement there was no premium left to sell. One possible reason, not checked here, is that the RBI's decisions were mostly expected, so its days moved the indexes about as much as their options had priced.

## Round 248: selling stock straddles only outside results months

Gao, Xing and Zhang (2018) found that US stock straddles bought a few days before earnings earn high returns, because implied volatility rises too little ahead of the news, so a seller of stock straddles is most often hurt in results months. Round 248 sold round 12's delta-hedged at-the-money straddles on the 50 stocks with the most option open interest, after dropping the shares whose results round 225 predicts inside the period from GDELT results news a year or a quarter before, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round248_plan.md`](docs/round248_plan.md)). The idea comes from that paper, not from any test-year result, so it is a new idea.

<!-- begin:round248 -->
| Results predicted from | Beyond the market a year | Before costs | Newey-West t | Years up | Qualifies? |
|:---|---:|---:|---:|---:|:---:|
| a year before | 1.5% | 11.4% | 0.38 | 1 of 4 | no |
| a quarter before | 1.4% | 11.3% | 0.35 | 2 of 4 | no |

Fit on expiries April 2017 to December 2020: sell round 12's hedged straddles on the 50 stocks with the most option open interest, leaving out those whose results GDELT news predicts in the period. Round 12's book without the exclusion made 1.8% a year beyond the market on the same window (t 0.43). Nothing qualified, so nothing was tested; the bar would have been p below 0.000148.
<!-- end:round248 -->

- **Costs, not results months, are the problem.** Before costs the book made 11.4% and 11.3% a year (t 2.74 and 2.71), up in every fit year, but round 12's charges on four option trades a month and the daily hedge took nearly all of it, as in round 12. Leaving out results months changed almost nothing.

## Round 249: selling index straddles across US Federal Reserve announcements

Beber and Brandt (2006) found that implied volatility rises before scheduled US macroeconomic announcements, the Fed's among them, and falls once they are out. The Fed announces after the Indian close, so Indian index options carry its decision overnight. Round 249 sold round 105's delta-hedged at-the-money straddle on the Nifty or Bank Nifty at the last Indian close on or before each scheduled Fed announcement and bought it back at the next Indian close, under [`docs/METHOD.md`](docs/METHOD.md) ([`docs/round249_plan.md`](docs/round249_plan.md)). It was chosen after round 247's fit on the RBI's announcements, not after any test-year result, so it is a new idea.

<!-- begin:round249 -->
| Index | A year after costs | Before costs | Newey-West t | Years up | Qualifies? |
|:---|---:|---:|---:|---:|:---:|
| Nifty | −0.6% | −0.1% | −0.92 | 3 of 5 | no |
| Bank Nifty | 0.2% | 0.6% | 0.32 | 4 of 5 | no |

Fit on July 2016 to December 2020 (35 scheduled Fed announcements): sell the nearest-expiry at-the-money straddle, delta-hedged, at the last Indian close on or before each announcement and buy it back at the next Indian close; months with no announcement count as zero. Nothing qualified, so nothing was tested; the bar would have been p below 0.000147.
<!-- end:round249 -->

- **Indian options price the Fed about right too.** Before costs the trade lost 0.1% a year on the Nifty and made 0.6% on Bank Nifty, close to round 247's result for the RBI, so scheduled policy news in either country left no premium to sell after four option trades.

---

## Round 250: liquid shares held only during the session, picked by a model trained on earlier years

The first round of the new approach in [`docs/NEW_SEARCH.md`](docs/NEW_SEARCH.md). Each day the 200 most traded EQ-series shares are ranked by a model of the next session's return (open to close): a ridge regression and LightGBM, averaged, on 24 ordinary price and volume measures (Gu, Kelly and Xiu 2020, with the overnight and session split of Lou, Polk and Skouras 2019), retrained each January on earlier years only. The N highest are bought and the N lowest sold at the next open, and both are closed at that day's close, under [`docs/METHOD.md`](docs/METHOD.md) rule 1b ([`docs/round250_plan.md`](docs/round250_plan.md)). Costs are today's intraday equity charges (STT 0.025% on the sale) plus 0.02% slippage a side, about 0.1% a round trip.

<!-- begin:round250 -->
| Setting | A year after costs | Before costs | Newey-West t | Years up | Qualifies? |
|:---|---:|---:|---:|---:|:---:|
| N = 10 | 101.4% | 149.6% | 11.80 | 10 of 10 | yes |
| N = 20 | 70.6% | 118.9% | 12.03 | 10 of 10 | yes |
| N = 40 | 42.1% | 90.3% | 9.47 | 10 of 10 | yes |

Fit on January 2011 to December 2020, each year predicted by a model trained only on earlier years. N = 10 was frozen.

| Test, January 2021 to November 2026 | |
|:---|---:|
| A year after costs | 53.4% |
| Sharpe ratio | 2.92 |
| Newey-West t (one-sided p) | 7.96 (1.1e-11) |
| Block-bootstrap p | 0.00005 |
| Years up | 6 of 6 |
| At 1.5 times the costs | 29.0% (p 2.3e-05) |
| Worst month | −12.2% |
| Bar | p below 0.000147 |
| **Verdict under rule 4** | **passes** |
<!-- end:round250 -->

**It passes the bar as written, but the checks after the test say not to trust it yet** ([`results/round250/checks.json`](results/round250/checks.json), `python r250checks.py`, descriptions only):

- **The edge is in the short side.** The shorts made about 66% a year after costs and the longs lost about 12%. The model sells shares that retail buyers favour (high recent overnight gains, high volatility, low prices) at the open and buys them back at the close.
- **It is almost all in shares without futures, at their opening-auction price.** 55.6% of the picks had a stock future. On those picks alone the shares' open to close made 5.4% a year (t 1.45), and the futures' own open to close, an independent source, made 0.3% (t 0.07). So the result rests on selling, at NSE's printed opening price, shares with no futures, and the futures market shows none of it where both exist.
- **It is about the size of its costs.** At twice the costs it makes 4.6% a year (t 0.70). Half a ₹0.05 tick a side on top of the plan's costs still leaves 43.1% (t 6.73), but the real cost of selling into a retail-heavy opening auction and buying back late in the day is not known from these files.
- **Price bands.** 38 of 14,590 short days closed at the day's high after a rise of 5% or more, a sign of an upper price band, where an intraday short cannot be bought back and is settled by NSE's auction at a penalty the backtest does not charge.

Under rule 5 this is a backtest pass, not a rule worth money: it needs a paper record with real opening-auction fills before any money goes in.

---

## Round 251: a weekly book of stock futures picked by a model trained on earlier years

Round 250's gain sat in shares without futures. Round 251 asked for an edge paid in futures prices: every fifth trading day, round 250's model (its 24 measures, ridge plus LightGBM, retrained each January on earlier years) ranks the universe's shares that have a stock future; the top N futures are held long and the bottom N short from the next close for five trading days, judged on the futures' own closes with round 10's slippage and today's futures charges ([`docs/round251_plan.md`](docs/round251_plan.md)).

<!-- begin:round251 -->
Data check: 89.2% of the 222 fit-year signal days had at least 40 shares with a future, short of 90%, because 24 of those days have no F&O file on disk. The round stopped there; it counts as idea 341.
<!-- end:round251 -->

## Round 252: round 251 with days that have no F&O file filled from the shares

Round 251's rule with two changes fixed before any fit: on a day with no F&O file the universe is carried from the latest file (up to five trading days back), and a held future earns its share's move on such days and the day after ([`docs/round252_plan.md`](docs/round252_plan.md)).

<!-- begin:round252 -->
| Setting | A year after costs | Before costs | Newey-West t | Years up | Daily beta to the Nifty | Qualifies? |
|:---|---:|---:|---:|---:|---:|:---:|
| N = 10 | 18.0% | 26.6% | 1.36 | 3 of 5 | -0.51 | no |
| N = 20 | 7.1% | 14.0% | 0.58 | 2 of 5 | -0.52 | no |

Fit on signal days from July 2016 to December 2020. Nothing qualified, so nothing was tested; the bar would have been p below 0.000146.
<!-- end:round252 -->

- **A lean against the market again.** Both books had a daily beta of about −0.5: the model sells the high-beta shares retail traders favour. Fits like that have failed every test so far.

## Round 253: a monthly book of stock futures picked by a model trained on twelve years of shares

Round 88 combined stock-futures scores with a model fitted on 36 monthly periods. Round 253 trains round 250's model on every share in its universe from October 2008, predicts a month ahead at each month end, holds the top and bottom N stock futures from the next close to the day after the next month end, and is judged beyond the market with its fit beta (Nifty hedge costs included), on round 252's futures returns ([`docs/round253_plan.md`](docs/round253_plan.md)).

<!-- begin:round253 -->
| Setting | Beyond the market, a year | Before costs | Newey-West t | Years up | Beta | Qualifies? |
|:---|---:|---:|---:|---:|---:|:---:|
| N = 10 | 12.6% | 15.0% | 0.87 | 3 of 5 | -0.41 | no |
| N = 20 | 15.0% | 17.0% | 1.23 | 2 of 5 | -0.61 | no |

Fit on month ends from July 2016 to December 2020. Nothing qualified, so nothing was tested; the bar would have been p below 0.000146.
<!-- end:round253 -->

- **Too weak once the lean is taken out.** Before the market was taken out the books made about 7% a year; beyond it, with betas of −0.41 and −0.61, the t stayed under 1.3.

---

## Round 254: switching to an ETF that trades cheap against others tracking the same thing

Petajisto (2017) found that ETF prices stray from their holdings' value and come back. Round 254 meant to hold, in four sleeves (Nifty 50, Nifty Next 50, Bank Nifty and gold), the oldest ETF of each kind and switch at the next close into a peer that had become at least 0.5% or 1.0% cheaper against it than usual, with peers found from prices alone (a correlation of 0.98 with the leader over 120 days and ₹25 lakh traded a day) and all trades at closes ([`docs/round254_plan.md`](docs/round254_plan.md)).

<!-- begin:round254 -->
Data check: on 2010 to 2020, at least two families had a liquid member on only 2.0% of days, against the 90% the plan asked for (Nifty 50 2.0%, Next 50 0.0%, Bank Nifty 6.9%, gold 2.6% of days). Indian ETFs other than the leaders traded too thinly before 2021 to fit a rule on, so the round stopped there; it counts as idea 344.
<!-- end:round254 -->

---

## Round 255: four retail breakout setups on the Nifty and Bank Nifty, traded within the session

At Ishaan's request the search turned to setups Indian trading influencers teach. Round 255 tested four: the previous day's high and low breakout, the central pivot range (CPR) breakout, the same breakout only after a narrow CPR, and only after an NR7 day (Crabel 1990). Levels are set from yesterday's bar; an entry is a stop at the level that fills only if the day opened on the near side and then reached it (no fill at an opening price), both sides are booked if both are hit, and the trade closes at the close, with today's index futures charges and doubled slippage ([`docs/round255_plan.md`](docs/round255_plan.md)).

<!-- begin:round255 -->
| Setup and index | A year after costs | Before costs | Newey-West t | Years up | Qualifies? |
|:---|---:|---:|---:|---:|:---:|
| prev_range nifty | 10.6% | 22.8% | 1.91 | 8 of 13 | no |
| prev_range bank | 2.3% | 17.4% | 0.48 | 7 of 13 | no |
| cpr nifty | 6.4% | 17.2% | 1.14 | 7 of 13 | no |
| cpr bank | 6.9% | 21.3% | 1.42 | 8 of 13 | no |
| narrow_cpr nifty | 2.6% | 5.5% | 1.93 | 8 of 13 | no |
| narrow_cpr bank | 2.5% | 6.3% | 1.13 | 7 of 13 | no |
| nr7 nifty | 3.0% | 5.1% | 2.88 | 8 of 13 | yes |
| nr7 bank | 3.2% | 6.1% | 1.62 | 9 of 13 | no |

Fit on 2008 to 2020. Only NR7 on the Nifty qualified. Its one test on January 2021 to November 2026: −0.6% a year (Newey-West t -0.78), 2 of 6 years up. **It fails.**
<!-- end:round255 -->

- **Before costs these breakouts made money on the fit years**, 5% to 23% a year, but trading every day at the index's level costs more than most of them earn, and the one that survived costs lost money once the years changed.

## Round 256: four retail swing-trading indicators on the Nifty future

Supertrend (10, 3), the 9/21-day EMA crossover, MACD (12, 26, 9) and Connors RSI(2), each with its usual settings, on round 5's Nifty book (signal at a close, trade at the next close, futures costs and carry), judged beyond the market with a fit beta ([`docs/round256_plan.md`](docs/round256_plan.md)).

<!-- begin:round256 -->
| Indicator | Beyond the market, a year | Before costs | Newey-West t | Years up | Qualifies? |
|:---|---:|---:|---:|---:|:---:|
| supertrend | 3.3% | 3.9% | 0.64 | 8 of 13 | no |
| ema_9_21 | 1.8% | 2.5% | 0.40 | 6 of 13 | no |
| macd | 5.1% | 6.6% | 1.06 | 6 of 13 | no |
| rsi2 | 0.1% | 1.0% | 0.06 | 7 of 13 | no |

Fit on 2008 to 2020. Nothing qualified, so nothing was tested.
<!-- end:round256 -->

## Round 257: Connors RSI(2) and Supertrend on every stock future

The same two rules on every stock future at once, for breadth: split-adjusted share prices for the signals, round 252's futures returns, capital split equally among open positions, judged beyond the market ([`docs/round257_plan.md`](docs/round257_plan.md)).

<!-- begin:round257 -->
| Rule | Beyond the market, a year | Before costs | Newey-West t | Years up | Qualifies? |
|:---|---:|---:|---:|---:|:---:|
| rsi2 | −17.8% | −10.4% | -2.47 | 0 of 5 | no |
| supertrend | 9.9% | 10.6% | 1.47 | 4 of 5 | no |

Fit on July 2016 to December 2020. Nothing qualified, so nothing was tested.
<!-- end:round257 -->

## Round 258: riding new listings after a strong first day

Buy a new listing at the close after a first day that ended at least 10% above the issue price and in the top quarter of its range, with ₹10 crore traded, and hold 5 or 20 days against a short Nifty future ([`docs/round258_plan.md`](docs/round258_plan.md)).

<!-- begin:round258 -->
Data check: 24 strong listings among 256 new listings from July 2013 to 2020, short of the 40 the plan asked for. The round stopped there; it counts as idea 355.
<!-- end:round258 -->

## Round 259: "open equals high" and "open equals low" on stock futures

The daily version of the popular intraday setup: a share whose open was its high and that closed at least 1% lower is sold, and one whose open was its low and closed at least 1% higher is bought, in its stock future at the next close, held 1 or 5 days ([`docs/round259_plan.md`](docs/round259_plan.md)).

<!-- begin:round259 -->
| Days held | Beyond the market, a year | Before costs | Newey-West t | Years up | Qualifies? |
|:---|---:|---:|---:|---:|:---:|
| 1 | −32.2% | −6.9% | -4.21 | 0 of 5 | no |
| 5 | −8.6% | −2.2% | -2.60 | 1 of 5 | no |

Fit on July 2016 to December 2020. Both settings lost money, so nothing was tested.
<!-- end:round259 -->

## Round 260: Donchian breakouts and Bollinger Band reversals on every stock future

The Turtle rule (enter on a 20-day breakout, exit on a 10-day one) and the Bollinger Band (20, 2) reversal, on round 257's book ([`docs/round260_plan.md`](docs/round260_plan.md)).

<!-- begin:round260 -->
| Rule | Beyond the market, a year | Before costs | Newey-West t | Years up | Qualifies? |
|:---|---:|---:|---:|---:|:---:|
| donchian | 8.9% | 10.2% | 1.41 | 4 of 5 | no |
| bollinger | −14.3% | −12.2% | -2.12 | 0 of 5 | no |

Fit on July 2016 to December 2020. Nothing qualified, so nothing was tested.
<!-- end:round260 -->

- **Trend rules on stock futures lean against the market.** Supertrend and the Donchian rule both made about 9% to 10% a year on the fit years, but with betas near −0.45; the reversal rules (RSI(2), Bollinger) lost money.

---

## Round 261: four intraday setups on minute bars of the Nifty and Bank Nifty futures

Minute bars from a public repository that offers them for backtesting (Nifty and Bank Nifty spot and nearest futures,
2008 to February 2023; it carries no licence file, so the bars are not copied into this repo). The setups: the
15-minute opening range breakout, the side of VWAP at 10:00, fading an opening gap of more than 0.3%, and trading the
first half hour's direction to the close; entries and exits on the futures, no fill at the opening auction
([`docs/round261_plan.md`](docs/round261_plan.md)). The minute closes match Yahoo's daily closes on 99.3% (Nifty) and
98.2% (Bank Nifty) of the fit days.

<!-- begin:round261 -->
| Setup | Index | After costs, a year | Before costs | Newey-West t | Years up | Qualifies? |
|:---|:---|---:|---:|---:|---:|:---:|
| 15-minute opening range breakout | Nifty | −10.1% | 7.3% | -3.73 | 3 of 10 | no |
| 15-minute opening range breakout | Bank Nifty | −6.4% | 15.8% | -1.55 | 2 of 10 | no |
| VWAP side at 10:00 | Nifty | −11.5% | 6.0% | -2.66 | 2 of 10 | no |
| VWAP side at 10:00 | Bank Nifty | −10.1% | 12.3% | -1.89 | 2 of 10 | no |
| gap fade | Nifty | −16.0% | −7.0% | -7.81 | 0 of 10 | no |
| gap fade | Bank Nifty | −18.2% | −4.5% | -6.61 | 0 of 10 | no |
| first-half-hour momentum | Nifty | −15.5% | 2.0% | -15.66 | 0 of 10 | no |
| first-half-hour momentum | Bank Nifty | −21.4% | 1.1% | -12.84 | 0 of 10 | no |

Fit on January 2011 to December 2020. Nothing qualified, so nothing was tested.
<!-- end:round261 -->

- **Intraday edges exist before costs and are smaller than the costs.** The opening range breakout on Bank Nifty
  made 15.8% a year before costs (t 3.8, all ten years up), but a round trip each day costs more than that; the costs
  were fixed in the plan and were not loosened after the fit.

---

## Round 262: the 9:20 short straddle on Nifty and Bank Nifty options

Selling the at-the-money straddle at 9:20 and buying it back by 15:15, with a stop on each leg, is the most taught
intraday option trade among Indian traders. Minute bars of the Nifty and Bank Nifty index and options come from the
Hugging Face dataset `thetrademarkk/india-index-options-1m` (CC BY-NC 4.0, offered for educational use, not copied
here). Those data start in May 2021, so this round fits on June 2021 to December 2023 and tests on January 2024 to
June 2026 ([`docs/round262_plan.md`](docs/round262_plan.md)). Returns are per rupee of the index's notional for one
straddle; on the margin a broker asks for, they would be several times larger with the same t.

<!-- begin:round262 -->
| Idea | Stop | After costs, a year | Before costs | Newey-West t | Years up | Qualifies? |
|:---|---:|---:|---:|---:|---:|:---:|
| Nifty, every day | 25% | −2.39% | 5.33% | -1.83 | 1 of 3 | no |
| Nifty, every day | 50% | −1.43% | 6.33% | -0.65 | 1 of 3 | no |
| Nifty, every day | none | −4.61% | 3.22% | -2.91 | 1 of 3 | no |
| Nifty, expiry days | 25% | 1.80% | 2.90% | 2.84 | 3 of 3 | yes |
| Nifty, expiry days | 50% | 1.87% | 2.99% | 3.05 | 3 of 3 | yes |
| Nifty, expiry days | none | −1.30% | −0.10% | -1.01 | 2 of 3 | no |
| Bank Nifty, every day | | data check failed: 48% of days priced | | | | no |

Fit on June 2021 to December 2023. The frozen rule, Nifty expiry days with a 50% stop, ran once on January 2024 to
June 2026:

| Test | After costs, a year | Sharpe | Newey-West t | p (Newey-West) | p (bootstrap) | Bar | At 1.5x costs | Years up | Passes? |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| Nifty expiry days, 50% stop | 2.14% | 1.54 | 2.96 | 0.0031 | 0.00035 | 0.000137 | 1.66% (p 0.013) | 3 of 3 | no |

By year: 2024 3.60%, 2025 0.66%, 2026 to June 0.91%.
<!-- end:round262 -->

- **The closest India rule yet, and still not a pass.** Selling the Nifty straddle at 9:20 on expiry days earned on
  data it never saw (p 0.003, bootstrap p 0.0003, every year up, positive at 1.5 times the costs), but the bar after
  365 tests is 0.000137. Most of the gain came in 2024; it was much smaller in 2025 and 2026, after SEBI's November 2024
  changes to weekly expiries, lot sizes and expiry-day margins. Selling it every day lost money after costs.
- **A step-by-step version for paper trading** is in [`docs/paper_920_straddle.md`](docs/paper_920_straddle.md).
- **ORB, VWAP and gap fades were not rerun on these data.** Round 261 fitted them on 2011 to 2020 and none survived
  costs, so under the rules there is nothing frozen to test.

---

## Round 263: "hero-zero" option buying on Nifty expiry afternoons

Buying cheap out-of-the-money Nifty options at 14:00 on expiry day and selling at a 3x target or by 15:15, as taught
on Indian trading YouTube and Instagram, on round 262's data and split ([`docs/round263_plan.md`](docs/round263_plan.md)).
India ideas 366 and 367; the bar is 0.05 / 367 = 0.000136.

<!-- begin:round263 -->
| Idea | Target | After costs, a year | Before costs | Newey-West t | Years up | Qualifies? |
|:---|---:|---:|---:|---:|---:|:---:|
| buy both sides 0.5% out of the money | 3x | −1.84% | −0.88% | -10.87 | 0 of 3 | no |
| buy both sides 0.5% out of the money | none | −2.00% | −1.04% | -10.99 | 0 of 3 | no |
| buy the side of the day's move | 3x | −1.26% | −0.77% | -3.05 | 0 of 3 | no |
| buy the side of the day's move | none | −1.22% | −0.73% | -3.22 | 0 of 3 | no |

Fit on June 2021 to December 2023. Nothing qualified, so nothing was tested.
<!-- end:round263 -->

- **Expiry-afternoon option buying loses, before costs too, in every year.** Time decay on the last afternoon outweighs
  the occasional 3x day; it is the losing side of round 262's trade.

---

## Round 264: trading the Nifty for the day on the morning put-call ratio

Long the Nifty from 9:20 to 15:15 when the nearest weekly expiry's put-call open-interest ratio at 9:20 is above 1.3,
short when below 0.7 ("follow"), or the reverse ("fade"), on round 262's data and split
([`docs/round264_plan.md`](docs/round264_plan.md)). India idea 368; the bar is 0.05 / 368 = 0.000136. On the fit years
the ratio was above 1.3 on 7% of days and below 0.7 on 24%.

<!-- begin:round264 -->
| Direction | After costs, a year | Before costs | Newey-West t | Years up | Qualifies? |
|:---|---:|---:|---:|---:|:---:|
| follow | −1.6% | 3.8% | -0.83 | 1 of 3 | no |
| fade | −9.4% | −4.0% | -4.07 | 0 of 3 | no |

Fit on June 2021 to December 2023. Nothing qualified, so nothing was tested.
<!-- end:round264 -->

- **The morning put-call ratio says little about the day.** Following it made 3.8% a year before costs (t 1.9) and lost
  money after them.

---

## Rounds 265 and 266: option skew and early option volume as signals for the Nifty

Two signals from the Hugging Face option minute data, on round 262's split (fit June 2021 to December 2023, test
January 2024 to June 2026), traded on the index with futures costs. Round 265 ([`docs/round265_plan.md`](docs/round265_plan.md)):
the gap between the implied volatility of a put 3% below spot and a call 3% above it at 15:15, as a 60-day z-score,
positioning for the next day (Xing, Zhang and Zhao: a steep put skew precedes falls). Round 266
([`docs/round266_plan.md`](docs/round266_plan.md)): call minus put trading volume near the money from 9:16 to 10:00, as a
40-day z-score, positioning from 10:00 to 15:15 (Pan and Poteshman: option volume carries informed flow). India ideas
369 and 370; the bar is 0.05 / 370 = 0.000135.

<!-- begin:round265 -->
| Round | Rule | Direction | After costs, a year | Before costs | Newey-West t | Years up | Qualifies? |
|:---|:---|:---|---:|---:|---:|---:|:---:|
| 265 | option skew → next day | paper | −9.3% | −6.2% | -2.01 | 0 of 3 | no |
| 265 | option skew → next day | reverse | 3.1% | 6.2% | 0.62 | 2 of 3 | no |
| 266 | early option volume → rest of day | follow | −9.9% | −4.7% | -3.14 | 0 of 3 | no |
| 266 | early option volume → rest of day | fade | −0.6% | 4.7% | -0.19 | 2 of 3 | no |

Fit on June 2021 to December 2023. Nothing qualified, so nothing was tested.
<!-- end:round265 -->

- **Neither option signal predicts the Nifty well enough to pay its costs.** A steep put skew was followed by rises,
  not falls, but too weakly to count; fading early option volume made 4.7% a year before costs and nothing after.

---

## Rounds 267 to 269: dealer gamma, F&O exclusions and expiry-week option unwinds

Three ideas from the idea playbook ([`docs/IDEA_METHODS.md`](docs/IDEA_METHODS.md)), India ideas 369 to 373 counted
with the batch; the bar is 0.05 / 373 = 0.000134. Nothing qualified on its fit years, so nothing was tested.

<!-- begin:round267 -->
| Round | Idea | Setting | After costs, a year | Before costs | Newey-West t | Years up |
|:---|:---|:---|---:|---:|---:|---:|
| 267 ([plan](docs/round267_plan.md)) | Nifty last half hour follows the day's move when dealers are short gamma (synthetic future, 15:00 to 15:28, fit June 2021 to 2023) | only when gamma is negative | −0.3% | 0.7% | −0.52 | 1 of 3 |
| 267 | | always | −3.7% | 3.3% | −2.38 | 0 of 3 |
| 268 ([plan](docs/round268_plan.md)) | Short stock futures dropped from F&O (fit July 2016 to 2020, 76 exclusions) | hedged with Nifty | 14.3% | 16.3% | 0.69 | 2 of 5 |
| 268 | | unhedged | 4.8% | 5.9% | 0.24 | 2 of 5 |
| 269 ([plan](docs/round269_plan.md)) | Expiry-week unwind of in-the-money stock options (fit October 2019 to 2020, physical settlement) | 10 a side | 1.3% | 4.4% | 0.25 | 1 of 2 |
| 269 | | 20 a side | −4.7% | −1.5% | −2.07 | 1 of 2 |
<!-- end:round267 -->

- **The hedging and forced-flow stories were too weak in India's data.** Dealers were short gamma on 18% of days and the
  last half hour then made little before costs; most of round 268's hedged return came from the long Nifty leg; and
  round 269's signal turned out to be the max-pain gap of rounds 57 to 60 in another form (rank correlation −0.83).

---

## Rounds 270 and 271: hedged stock straddles by idiosyncratic volatility, and IPO anchor unlocks

India ideas 374 to 376; the bar is 0.05 / 376 = 0.000133.

<!-- begin:round270 -->
- **Round 270** ([plan](docs/round270_plan.md)): sell delta-hedged stock straddles of the most idiosyncratically volatile
  F&O stocks and buy them on the calmest (Cao and Han, 2013), monthly, fit July 2016 to 2020. Before costs it made 8.6%
  a year (t 2.97, every year up), but after option slippage it lost 37.9% a year: stock-option spreads on cheap, volatile
  stocks swamp the edge. Did not qualify.
- **Round 271** ([plan](docs/round271_plan.md)), long-only share books:
  - Shares returning from trade-for-trade (series BE) to normal trading: 19% to 21% a year after costs on 2010 to 2020,
    t 1.2. Did not qualify.
  - Buying new listings 5 days after the anchor investors' lock-in ends (day 30; day 90 too from April 2022), held 10
    days: qualified on July 2013 to 2020 (36.6% a year, t 3.26, 8 of 8 years up). **On January 2021 to November 2026 it
    made 38.2% a year after costs, t 3.75, every year up, positive at 1.5 times costs, but its p of 0.000182 and
    bootstrap p of 0.00035 miss the bar of 0.000133: not a pass.** It was invested on 92% of test days with a beta of
    0.85 to the Nifty; without the market it made about 28% a year (t 3.0).
<!-- end:round270 -->

- **The IPO anchor-unlock book is the second near miss of the new search** after round 262. It is a long book of small
  new listings, so much of its return is the market's.

---

## Rounds 272 and 273: smart-beta index changes and the share of lottery calls

India ideas 377 and 378; the bar is 0.05 / 378 = 0.000132. Neither qualified on its fit years, so nothing was tested.

<!-- begin:round272 -->
- **Round 272** ([plan](docs/round272_plan.md)): additions to and deletions from seven smart-beta and secondary indices
  (Midcap 150, Smallcap 250, Alpha 50, Low Volatility 30, Quality 30 and two momentum indices), from 218 change notices
  on niftyindices.com, traded from the day after the announcement to the day before the change, hedged with the Nifty
  future. Fit May 2016 to 2020 (648 legs): −1.1% a year after costs, 2.2% before, t −0.30, 2 of 5 years up.
- **Round 273** ([plan](docs/round273_plan.md)): the weekly share of stock-option premium in cheap far out-of-the-money
  calls, as a contrarian (or following) Nifty tilt. Fit November 2016 to 2020: contrarian 3.4% a year after costs,
  t 0.49; following −5.0%.
<!-- end:round272 -->

- **Index-change flows in the smaller indices, and retail lottery demand, carried no usable signal** on the fit years.

---

## Round 274: share lending demand in stock futures

Cohen, Diether and Malloy (2007) found that US shares fall after both the quantity on loan and the borrowing fee rise,
because more traders want to short them. Round 274 ([plan](docs/round274_plan.md)) read NSE's daily share-lending files
for the first time and, each month, sold the futures of the 5 stocks where both rose most and bought the 5 where both
fell most, on round 10's machine. India idea 379; the bar is 0.05 / 379 = 0.000132.

<!-- begin:round274 -->
| Stocks a side | Beyond the market a year | Before costs | Newey-West t | Years up | Months skipped | Qualifies? |
|---:|---:|---:|---:|---:|---:|:---:|
| 5 | −8.7% | −5.1% | −0.96 | 1 of 5 | 4 of 54 | no |

Fit on monthly expiries July 2016 to December 2020. The 10-a-side setting was not fitted, because 9 of 54 months had
too few stocks on one side. Nothing qualified, so nothing was tested.
<!-- end:round274 -->

- **Lending demand says little about India's futures stocks.** The market is not as thin as feared (a median of 121
  futures stocks lent in two months running), but the book lost money before costs too. Large shares can be sold
  through their futures, so a loan here need not mean a bet against the share.
- **Three more ideas stopped before becoming rounds** ([`docs/screens_24dec2026.md`](docs/screens_24dec2026.md)): MSCI and
  FTSE index changes (both publishers' terms bar automated collection), selling Nifty's expiry straddle at 11:00 only when it
  is dear (built after round 262's result, so paper record only), and dispersion (stock straddles cost more than the
  Nifty's).

## Round 275: Sovereign Gold Bonds bought at a discount before redemption

The RBI buys its gold bonds back at the gold price on fixed dates, every six months after year five, but on NSE
(series GB, never used by a round before) they sometimes trade below their gold value. Round 275
([plan](docs/round275_plan.md)) bought a bond at the day's average price when its discount to gold passed a threshold
20 or 40 trading days before a redemption date, hedged the gold with Gold BeES, and sold it back to the RBI at its
published price. Redemption dates and prices come from RBI's press releases (source: Reserve Bank of India). India
idea 380; the plan used a bar of 0.05 / 381 = 0.000131.

<!-- begin:round275 -->
| Discount | Lead | After costs, a year of capital used | Before costs | Newey-West t | Years up | Trades | Qualifies? |
|---:|---:|---:|---:|---:|---:|---:|:---:|
| 2% | 20 days | 6.1% | 9.2% | 1.14 | 2 of 3 | 11 | no |
| 2% | 40 days | 4.35% | 7.5% | 2.51 | 3 of 3 | 16 | yes |
| 3% | 20 days | 4.7% | 6.8% | 1.03 | 1 of 3 | 7 | no |
| 3% | 40 days | 6.2% | 8.4% | 1.84 | 2 of 3 | 9 | no |
| 4% | 20 days | 1.2% | 2.4% | 0.51 | 1 of 3 | 4 | no |
| 4% | 40 days | 2.0% | 3.0% | 0.71 | 1 of 3 | 4 | no |

Fit on November 2020 (the first early redemptions) to December 2022. **Test, January 2023 to December 2026, 2% and 40
days:** 3.9% a year after costs (6.6% before), Newey-West t 1.88, p 0.033, bootstrap p 0.047, 4 of 4 years up, 62
trades; at 1.5 times costs 2.5% a year, p 0.11. **Fails** the bar and the 1.5-times-costs check.
<!-- end:round275 -->

- **The discount is real but small and thin.** A trade made about 2% on average, the median trade was about Rs 70,000,
  and the cost of shorting Gold BeES is not charged, so even a pass would have been a small book.
- **Tender offers could not be collected.** Buying the targets of open offers and tender buybacks below the offer
  price needs SEBI's lists of offers. SEBI's terms allow it, but its site blocked the list requests, so the idea was
  dropped with no plan, no data and nothing counted. The India count is 380, bar 0.000132.

---

## Crypto round C1: four trend filters on Bitcoin

At Ishaan's request crypto is searched separately from India: rounds C1, C2 and on, their own count of ideas and their
own bar, and a crypto result never counts for India or the other way round
([`docs/crypto/METHOD.md`](docs/crypto/METHOD.md)). Data are Yahoo's daily Bitcoin closes (UTC days); exchanges' own
minute files are not reachable from here. Positions are long Bitcoin or cash, with 0.3% a side for an Indian
exchange's fee and slippage. Beside every result are the returns after India's 30% tax on each round trip's gain (no
loss relief) and 1% TDS on each sale, once with the TDS recovered at the year's end and once with it lost. Fit on 2015
to 2020, one test on January 2021 to November 2026. C1 tested four trend filters
([`docs/crypto/C1_plan.md`](docs/crypto/C1_plan.md)); 4 crypto tests, so the crypto bar is 0.05 / 4 = 0.0125.

<!-- begin:cryptoC1 -->
| Rule | Fit after costs (t) | Test after costs | Before costs | After tax, TDS back | After tax, TDS lost | Newey-West t | Bootstrap p | Years up | Passes? |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| 20-day momentum | 94.7% (3.05) | 13.9% | 25.7% | 6.3% | −22.4% | 0.73 | 0.229 | 3 of 6 | no |
| close above its 50-day average | 101.3% (2.98) | 33.2% | 39.3% | 20.8% | 9.1% | 1.71 | 0.050 | 5 of 6 | no |
| close above its 200-day average | 101.0% (2.69) | 21.2% | 23.6% | 15.4% | 10.9% | 1.23 | 0.113 | 2 of 6 | no |
| 50-day average above 200-day | 94.2% (2.43) | 15.8% | 16.4% | 11.6% | 11.0% | 0.99 | 0.146 | 3 of 6 | no |

Holding Bitcoin through the test years made 29.0% a year before costs and tax (t 1.21,
worst fall −73.0%).
<!-- end:cryptoC1 -->

- **Trend filters did not pass the crypto bar.** Holding Bitcoin above its 50-day average came closest: 33% a year after
  costs (p 0.046 against 0.0125), and after India's tax and TDS 9% to 21% a year. The filters mostly cut Bitcoin's
  worst falls rather than adding return.

---

## Crypto round C2: weekends, dips, the turn of the month, the halving cycle and RSI 2 on Bitcoin

Five setups often taught for crypto, none built on C1's test result ([`docs/crypto/C2_plan.md`](docs/crypto/C2_plan.md)).
9 crypto tests so far, so the crypto bar is 0.05 / 9 = 0.0056.

<!-- begin:cryptoC2 -->
| Rule | Fit after costs (t) | Test after costs | Before costs | After tax, TDS back | After tax, TDS lost | Newey-West t | Bootstrap p | Years up | Passes? |
|:---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| weekends only | −13.4% (-1.38) | not tested | | | | | | | no |
| 5 days after a fall of 5% | −5.6% (-0.35) | not tested | | | | | | | no |
| turn of the month | 29.4% (3.14) | −0.7% | 6.5% | −17.6% | −19.6% | -0.07 | 0.517 | 2 of 6 | no |
| 18 months after each halving | 87.0% (2.21) | not tested | | | | | | | no |
| RSI 2 below 10 | 9.3% (0.87) | not tested | | | | | | | no |
<!-- end:cryptoC2 -->

- **The turn of the month qualified on 2015 to 2020 and made nothing after.** It made 29% a year after costs on the fit
  years (t 3.1) and −0.7% a year on 2021 to November 2026.

---

## Crypto round C3: volatility-managed Bitcoin, Bitcoin-Ether rotation and weekdays only

Three more ideas ([`docs/crypto/C3_plan.md`](docs/crypto/C3_plan.md)), none a trend filter on one coin's own price
(C1 tested those on the test years). Ether's daily closes start in November 2017, so the rotation fits on 2018 to 2020
only. 12 crypto tests so far, so the crypto bar is 0.05 / 12 = 0.0042.

<!-- begin:cryptoC3 -->
| Rule | Fit years | Fit after costs (t) | Test after costs | Before costs | Holding Bitcoin | After tax, TDS back | After tax, TDS lost | Newey-West t | Bootstrap p | Years up | Passes? |
|:---|:---|---:|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| volatility-managed Bitcoin | 2015 to 2020 | 88.6% (2.72) | 26.2% | 26.5% | 29.0% | 19.1% | 19.0% | 1.17 | 0.109 | 3 of 6 | no |
| Bitcoin-Ether rotation | 2018 to 2020 | 66.5% (1.23) | not tested | | | | | | | | no |
| weekdays only | 2015 to 2020 | 50.4% (1.58) | not tested | | | | | | | | no |
<!-- end:cryptoC3 -->

- **Scaling Bitcoin down when it is volatile did not beat holding it.** It qualified on 2015 to 2020 (t 2.7) and made
  26% a year after costs on 2021 to November 2026, against 29% for plain holding, with nearly the same worst fall.

---

## Crypto round C4: Bitcoin held into scheduled Fed announcements

Bitcoin held over the UTC day before and the day of each scheduled FOMC announcement, cash otherwise, with the dates
from the Fed's own meeting pages ([`docs/crypto/C4_plan.md`](docs/crypto/C4_plan.md)). 13 crypto tests so far, so the
crypto bar is 0.05 / 13 = 0.0038.

<!-- begin:cryptoC4 -->
| Rule | Days held | Fit after costs | Before costs | Newey-West t | Years up | Qualifies? |
|:---|---:|---:|---:|---:|---:|:---:|
| Fed announcement days | 94 | −1.1% | 3.6% | -0.14 | 2 of 6 | no |

Fit on 2015 to 2020. It did not qualify, so it was not tested.
<!-- end:cryptoC4 -->

- **Fed days carry no Bitcoin drift.** Held only over announcement days, Bitcoin made 3.6% a year before costs on
  2015 to 2020.

---

## Crypto round C5: Wikipedia attention spikes and an Ether catch-up

Two ideas ([`docs/crypto/C5_plan.md`](docs/crypto/C5_plan.md)): step out of Bitcoin for a week after daily views of
the English Wikipedia article "Bitcoin" jump above twice their 30-day average, and hold Ether the day after Bitcoin
beats it by more than 3%. Page views come from BigQuery's public copy of Wikimedia's dumps (CC0); Wikimedia's own
pageview service refused the project's generic client name. 15 crypto tests so far, so the crypto bar is
0.05 / 15 = 0.0033.

<!-- begin:cryptoC5 -->
| Rule | Fit years | Days held | Fit after costs | Before costs | Holding Bitcoin | Newey-West t | Years up | Qualifies? |
|:---|:---|---:|---:|---:|---:|---:|---:|:---:|
| cash for 7 days after a Wikipedia attention spike | 2015 to 2020 | 92% | 97.8% | 100.2% | 118.2% | 2.83 | 5 of 6 | yes |
| Ether the day after Bitcoin beats it by 3% | 2018 to 2020 | 9% | −27.5% | −9.7% | 54.3% | -1.85 | 0 of 3 | no |

The attention filter qualified but was not tested: the test years' page views would scan about 8.2 TB in BigQuery
(about $47), and the rule held Bitcoin on 92% of days, so its test would mostly measure holding Bitcoin, which made
29% a year at t 1.21 on the test years. It stays counted in the bar.
<!-- end:cryptoC5 -->

- **Attention spikes did not help on the fit years.** Stepping out after spikes made 97.8% a year against 118% for
  holding Bitcoin over the same months.

---

## Crypto rounds C6 to C8: momentum and low volatility across Binance coins

Weekly books of 5 coins out of the 30 Binance USDT coins with the most trading, picked by 21-day momentum (Liu,
Tsyvinski and Wu) or by lowest 30-day volatility, from Binance's public daily candles for 792 USDT pairs, delisted
pairs included ([`docs/crypto/C6_plan.md`](docs/crypto/C6_plan.md)). Two data checks failed before anything was
fitted, and each failure counts.

<!-- begin:cryptoC6 -->
- **C6** (crypto ideas 16 and 17): data check failed. Binance's BTCUSDT close was within 1% of Yahoo's BTC-USD close
  on 86% of 2018 to 2020 days (needed 99%), because USDT itself traded below the dollar in 2018 and 2019.
- **C7** (ideas 18 and 19, [`docs/crypto/C7_plan.md`](docs/crypto/C7_plan.md)): data check on returns. The returns
  matched (correlation 0.989), but only 78% of 2018 to 2020 Sundays had 15 eligible coins (needed
  90%): Binance listed only a handful of USDT coins before September 2018.
- **C8** (ideas 20 and 21, [`docs/crypto/C8_plan.md`](docs/crypto/C8_plan.md)): the same books fitted from October
  2018 to December 2020. Data check passed (correlation 0.991, 15 or more coins on every Sunday). 21 crypto
  tests so far, so the crypto bar is 0.05 / 21 = 0.0024.

| Book | Fit after costs | Before costs | Holding Bitcoin | Turnover a year | Newey-West t | Years up | Qualifies? |
|:---|---:|---:|---:|---:|---:|---:|:---:|
| 5 coins with the best 21-day return | 114.7% | 128.4% | 96.3% | 42x | 1.53 | 1 of 3 | no |
| 5 coins with the lowest 30-day volatility | 70.9% | 80.2% | 96.3% | 29x | 1.30 | 2 of 3 | no |

Fit on October 2018 to December 2020. Neither book qualified, so neither was tested.
<!-- end:cryptoC6 -->

- **Coin momentum made more than Bitcoin on the fit years, but too unevenly to count.** It made 115% a year after
  costs against 96% for holding Bitcoin, with only 1 of 3 years up and t 1.5. It turned its book over about 42 times
  a year, so Indian exchange fees took about 14% a year.

---

## Crypto round C9: buying new USDT listings on Binance

Buying each coin two days after its USDT pair first trades on Binance and holding it 7 or 30 days, all such coins
sharing the book equally ([`docs/crypto/C9_plan.md`](docs/crypto/C9_plan.md)). 185 new USDT pairs in 2018 to 2020. Crypto
ideas 22 and 23; the crypto bar is 0.05 / 23 = 0.0022. Annual figures are twelve times the mean month, so they can fall
below −100% when months lose heavily.

<!-- begin:cryptoC9 -->
| Hold | Fit after costs, a year | Before costs | Holding Bitcoin | Days invested | Newey-West t | Years up | Qualifies? |
|:---|---:|---:|---:|---:|---:|---:|:---:|
| 7 days | −106.0% | −84.5% | 55.0% | 54% | -1.13 | 0 of 3 | no |
| 30 days | −51.5% | −41.2% | 55.0% | 83% | -0.82 | 0 of 3 | no |

Fit on 2018 to 2020. Nothing qualified, so nothing was tested.
<!-- end:cryptoC9 -->

- **New listings fell after their first days.** Bought on day two, they lost money in every fit year, before costs too.

---

## Crypto rounds C10 to C11: reversal, volume shocks and altcoin season across Binance coins

Three more books on round C8's Binance universe and fit (October 2018 to December 2020; test January 2021 to November
2026): buying the 30 most traded coins' 5 worst weekly losers (short-term reversal) or 5 biggest volume surges
([`docs/crypto/C10_plan.md`](docs/crypto/C10_plan.md)), and holding the 10 largest altcoins only while they beat Bitcoin
over the last 30 or 60 days, Bitcoin otherwise ([`docs/crypto/C11_plan.md`](docs/crypto/C11_plan.md)). Crypto ideas 24
to 26; the crypto bar is 0.05 / 26 = 0.0019.

<!-- begin:cryptoC10 -->
| Round | Book | After costs, a year | Before costs | Holding Bitcoin | Newey-West t | Years up | Qualifies? |
|:---|:---|---:|---:|---:|---:|---:|:---:|
| C10 | 5 worst 7-day returns | 5.7% | 30.4% | 96.3% | 0.15 | 1 of 3 | no |
| C10 | 5 biggest volume surges | 36.0% | 50.5% | 96.3% | 0.81 | 1 of 3 | no |
| C11 | altcoins when they beat Bitcoin over 30 days | 68.5% | 74.1% | 96.3% | 1.29 | 2 of 3 | no |
| C11 | altcoins when they beat Bitcoin over 60 days | 81.3% | 86.6% | 96.3% | 1.36 | 2 of 3 | no |

Fit on October 2018 to December 2020. Nothing qualified, so nothing was tested.
<!-- end:cryptoC10 -->

- **None of the three beat simply holding Bitcoin** (96% a year over the same months), and none was steady enough to
  qualify.

---

## Crypto rounds C12 to C15: funding rates on Binance perpetuals

Funding-rate ideas from the playbook on Binance's public USDT-perpetual files (931 contracts, delisted included,
funding settlements and daily candles; [`scripts/crypto/binance_um.py`](scripts/crypto/binance_um.py)). Perpetuals start
in 2020, so these rounds fit on 2020 to 2022 and test on 2023 to November 2026. Costs: 0.3% a side on spot, 0.07% on
perpetuals. Crypto ideas 27 to 30; the crypto bar is 0.05 / 30 = 0.0017.

<!-- begin:cryptoC12 -->
| Round | Idea | Setting | After costs, a year | Before costs | Newey-West t | Years up | Qualifies? |
|:---|:---|:---|---:|---:|---:|---:|:---:|
| C12 ([plan](docs/crypto/C12_plan.md)) | Cash and carry: long spot, short perpetual where 30-day funding clears a hurdle | | data check failed: 15 eligible coins on 88.5% of 2020 Sundays (needed 90%) | | | | no |
| C13 ([plan](docs/crypto/C13_plan.md)) | C12 again, fit from June 2020 | hurdle 20% a year | 16.5% | 22.1% | 1.82 | 2 of 3 | no |
| C14 ([plan](docs/crypto/C14_plan.md)) | Long the 5 lowest-funding, short the 5 highest-funding perpetuals | daily | 87.3% | 104.9% | 0.93 | 2 of 3 | no |
| C15 ([plan](docs/crypto/C15_plan.md)) | Hold Bitcoin only while 7-day funding is below its yearly 90th percentile | 90th | 43.1% | 44.9% | 0.86 | 2 of 3 | no |
<!-- end:cryptoC12 -->

- **The funding carry was real in 2020 and 2021 and gone in 2022.** The cash-and-carry book earned almost all its return
  from funding (about 22% a year before costs, Sharpe 1.7, worst fall 2%), but with only 31 fit months its t was 1.8,
  short of 2; in 2022 no coin's funding cleared the hurdle and the book sat in cash. The cross-sectional funding book was
  a momentum tilt in disguise, and the funding filter did not avoid the 2022 crash.

---

## Crypto rounds C16 to C17: shorting new perpetuals, and one perpetuals ensemble

Crypto ideas 31 and 32; the crypto bar is 0.05 / 32 = 0.0016. Fit June 2020 to 2022, test 2023 to November 2026.

<!-- begin:cryptoC16 -->
- **C16** ([plan](docs/crypto/C16_plan.md)): short each newly listed Binance USDT perpetual against a long Bitcoin
  perpetual for 10 or 30 days (Miller 1977: overpriced listings fall once shorting is possible). The 30-day hold
  qualified on the fit (105% a year after costs, t 2.65). **On the test it made 50.7% a year, t 1.00, p 0.16, 2 of 4 years
  up: fails.** Most of the return was the Bitcoin leg; the short side alone made 9.5% a year, and shorts paid funding.
- **C17** ([plan](docs/crypto/C17_plan.md)): one fixed ensemble of five perpetual signals (funding, 30-day and 7-day
  returns, volatility, volume surge), counted once. Data check failed: 40 eligible perpetuals on only 82% of fit days
  (needed 90%), because few were listed before November 2020. Nothing fitted.
<!-- end:cryptoC16 -->

---

## Crypto round C18: buying after a leverage flush

When a price and the open interest of its perpetual fall together, leveraged positions are being closed by force, and
the price might recover once that selling ends. The rule buys one of the 20 most traded Binance perpetuals an hour after
both fell by two standard deviations over four hours, and holds 24 or 72 hours
([`docs/crypto/C18_plan.md`](docs/crypto/C18_plan.md)). Crypto idea 33; the crypto bar is 0.05 / 33 = 0.0015.

<!-- begin:cryptoC18 -->
| Hold | After costs, a year | Before costs | Newey-West t | Years up | Trades | Mean per flush trade | Mean after a plain fall | Qualifies? |
|:---|---:|---:|---:|---:|---:|---:|---:|:---:|
| 24 hours | 11.3% | 14.1% | 0.63 | 2 of 3 | 375 | −0.5% | −0.4% | no |
| 72 hours | −1.9% | 0.5% | −0.07 | 2 of 3 | 315 | −2.9% | −1.0% | no |

Fit on October 2020 to December 2022 (Bitcoin alone until 2022, when other coins' open interest starts). Nothing
qualified, so nothing was tested.
<!-- end:cryptoC18 -->

- **Falling open interest did not mark the bottom.** Coins kept falling after a flush, and by more than after a sharp
  fall without one (3-day gap −1.9%, t −1.88). Bitcoin alone made 17% to 19% a year, but from about 50 trades; the
  other coins lost in 2022.

## Crypto rounds C19 to C22: futures basis, two margin pools and on-chain value

Four structures not tried before, each fitted on June 2020 to December 2022 and, if it qualified, tested on January 2023
to November 2026. Crypto ideas 34 to 37; the crypto bar is 0.05 / 37 = 0.00135.

- **C19, buying a coin and selling its quarterly future to expiry** ([plan](docs/crypto/C19_plan.md)), and **C20,
  selling the quarterly against the perpetual when the quarterly's premium beats recent funding**
  ([plan](docs/crypto/C20_plan.md)): both **failed their data check**. Only 62% and 61% of fit expiries settled within
  0.5% of the index's hourly close (the plan asked 90%); settlement averages the index over half an hour, which hourly
  files cannot pin down. Nothing was fitted.
- **C21, the funding gap between a coin's coin-margined and USDT perpetuals** ([plan](docs/crypto/C21_plan.md)):
  **failed its data check**. Coin-margined funding before July 2022 had to be rebuilt from Binance's premium files, and
  the rebuild correlated 0.68 with the real files on July to December 2022 (the plan asked 0.8), mostly because of a
  few extreme settlements such as the FTX collapse. Nothing was fitted.
- **C22, on-chain value** ([plan](docs/crypto/C22_plan.md)): Ethereum tokens with a Binance perpetual, ranked each week
  on active addresses against market value (Cong, Karolyi, Tang and Zhao, 2025), long the top third and short the
  bottom third. Its rank correlation with past reversal signals was near zero, so it counts as new.

<!-- begin:cryptoC22 -->
| | After costs, a year | Before costs | Newey-West t | p | Bootstrap p | Years up | 1.5x costs |
|:---|---:|---:|---:|---:|---:|---:|---:|
| Fit, June 2020 to December 2022 | 56.4% | 58.5% | 2.36 | | | 3 of 3 | |
| Test, January 2023 to November 2026 | 18.3% | | 1.81 | 0.039 | 0.033 | 2 of 4 | 17.1%, p 0.049 |

C22 qualified on the fit and **fails** its test: p 0.039 against 0.00135, and only 2 of 4 years up (2023 +46%, 2024
+32%, 2025 −0.4%, 2026 to November −8.5%). After India's 30% tax and 1% TDS on each sale, it loses about 10% a year.
<!-- end:cryptoC22 -->

- **The on-chain premium faded.** It earned 35% a year in the first half of the test and 2% in the second, and nearly
  all of the fit's gain came from the long side.

---

## The core models on real AAPL

Source: `python scripts/make_figures.py --source real --symbol AAPL` on 30 Jul 2019; every number is in [`results/real/aapl.json`](results/real/aapl.json). Notebooks 01 and 02 run the same code with more detail.

**Replay.** 1,315,842 messages replayed in 0.38 s, zero invariant violations, 63,697,209 shares added = 5,313,386 executed + 58,383,823 cancelled. Median spread 2 ticks.

![Resting depth by price level, AAPL](docs/figures/aapl_book.png)

**Hawkes.** Fitted in each of the 13 half-hour windows, the 6-d exponential model is stable through the day: branching ratio 0.62 to 0.66, decay about 3,300 to 3,600/s (a time scale of 0.3 ms). Time rescaling strongly prefers it to Poisson (KS 0.080 to 0.107 against 0.42 to 0.51) but still rejects it, which the kernel mixture above addresses.

![Hawkes branching matrix and time-rescaling QQ, AAPL](docs/figures/aapl_hawkes.png)

**Quotes.** $\sigma = 0.0094$ USD/√s, $A = 0.41$/s and $k = 210$ per USD from 19,012 market orders. The exact GLFT half-spread at zero inventory is 0.52 cents with $\gamma = 0.5$; the closed form is within 2% for $|q| \le 3$ lots.

![Exact GLFT quotes vs closed form, AAPL](docs/figures/aapl_glft.png)

**Market making, one day.** Symmetric −$850, Avellaneda-Stoikov −$19 (140 fills; it quotes wide and rarely trades), GLFT −$1,735. Markouts are negative from 100 ms on (about −0.5 c/share) and stay negative for a minute. Notebook 02 shows that adding latency (0 to 50 ms) makes GLFT lose more (−$1,746 to −$1,935), and that raising risk aversion from 0.05 to 10 shrinks the loss (−$2,395 to −$1,268) without removing it.

![P&L paths and markouts, AAPL](docs/figures/aapl_backtest.png)

**Execution.** Selling 20,000 shares over 600 s in 20 slices from 64 start times, with $\eta = 3.1\times10^{-4}$ and $\epsilon = 0.82$ c/share from walking the book. Front-loading costs more than the model predicts: at $\lambda = 3\times10^{-5}$, +0.66 c/share over TWAP (standard error 0.34) against a predicted +0.13; the gap is about 1.6 standard errors with 64 starts, so not significant.

![Almgren-Chriss frontier and replayed shortfall, AAPL](docs/figures/aapl_execution.png)

**Queue position.** Of limit orders arriving at the best price, 22% of those opening a new level trade before leaving the book, against 13% with 1 to 199 shares ahead and 6% with 1,000 to 1,999 ahead.

![Fill probability vs queue position, AAPL](docs/figures/aapl_queue.png)

---

## The simulated test bed

Source: `python scripts/make_figures.py` on one simulated hour (seed 2026, 231,740 messages); every number below is in [`results/synthetic.json`](results/synthetic.json). The generator is the 6-d Hawkes process in [`flow.py`](python/tickforge/flow.py) (branching ratio 0.35) placing orders on a real `MatchingEngine`. It is a test bed, not a claim about any market: it checks that the estimators recover known parameters and that the backtest machinery behaves, and it shows how a market without informed traders flatters market making. The real-data version of every result below is in [The core models on real AAPL](#the-core-models-on-real-aapl).

**The book.** The replay audit finds zero invariant violations and conserves shares (21,233,600 added = 5,559,400 executed + 15,670,300 cancelled).

![Resting depth by price level, simulated](docs/figures/synthetic_book.png)

**Hawkes fit.** 221,274 events at the touch, fitted in about 10 s with a shared decay. The recovered branching matrix is within 0.038 of the truth in every entry, $\hat\beta = 20.8$/s against a true 20, and the branching ratio is 0.353 against 0.35. Time rescaling accepts the Hawkes model (KS statistic 0.0021, p = 0.29) and decisively rejects a Poisson model with the same mean rates (KS 0.067, p-value 0 to double precision). AIC improves by 18,519.

![True vs fitted branching matrix and time-rescaling QQ plot, simulated](docs/figures/synthetic_hawkes.png)

**Quotes.** Calibration gives $\sigma = 0.0076$ USD/√s, $A = 4.42$/s and $k = 154$ per USD from 33,387 market orders. With $\gamma = 0.5$ the exact GLFT half-spread at zero inventory is 0.66 cents, and the closed form is within 0.87% of the exact solution for $|q| \le 3$ lots. It diverges near the inventory limit, where the exact solution quotes much more aggressively on the side that reduces inventory.

![Exact GLFT quotes vs closed form, simulated](docs/figures/synthetic_glft.png)

**Market making.** One hour, 100-share lots, at most 10 lots of inventory, 100 µs latency, 0.20 c/share rebate, 0.30 c/share taker fee:

| Policy | P&L | Fills | Shares | Spread capture | Inventory | Rebates | Liquidation | Max \|inventory\| |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Symmetric, 1 tick | $321.3 | 1,001 | 100,100 | $838.0 | −$714.5 | $200.2 | −$2.4 | 1,000 |
| Avellaneda-Stoikov | $325.2 | 336 | 33,600 | $243.0 | $15.0 | $67.2 | $0.0 | 400 |
| GLFT | $667.1 | 1,367 | 136,700 | $1,033.0 | −$638.5 | $273.4 | −$0.8 | 1,000 |

![P&L paths and markouts, simulated](docs/figures/synthetic_backtest.png)

> **Read this table as a test of the machinery, not as evidence of an edge.** Markouts stay positive at every horizon from 0 to 60 s (0.53 to 0.86 cents/share): the simulator has no informed traders, so passive fills are not adversely selected. On a real venue the same markout curve is the first thing to check, and it typically turns negative within seconds. The large negative inventory P&L for the two policies that hit the inventory limit comes from the simulated mid trending (its 600 s variance is about 2.7 times what 1-second volatility implies; notebook 02 measures this).

**Execution.** Selling 20,000 shares over 600 s in 20 slices from 50 start times. Book-walk calibration gives $\eta = 6.1\times10^{-5}$ and $\epsilon = 0.53$ c/share. The figure plots shortfall minus TWAP on the same start times, against the model's expected difference:

| Risk aversion $\lambda$ | Replayed − TWAP (c/share) | 95% CI half-width | Model E[cost] − TWAP |
|---|---:|---:|---:|
| 1e−6 | −0.09 | 0.13 | +0.0005 |
| 3e−6 | −0.19 | 0.34 | +0.004 |
| 1e−5 | −0.54 | 0.95 | +0.030 |
| 3e−5 | −0.92 | 1.87 | +0.128 |

No difference is statistically distinguishable from zero. The model's predicted cost premium for front-loading is tiny next to the price risk, and the replay has only temporary impact: the virtual book refills between slices.

![Almgren-Chriss frontier and replayed shortfall, simulated](docs/figures/synthetic_execution.png)

**Queue position.** Of limit orders arriving at the best price, 63% of those with 1-199 shares ahead trade before leaving the book, against 25% with 8,000-15,999 ahead. Orders that open a new level (0 ahead) fill less often (58%) than those that join one with a short queue.

![Fill probability vs queue position, simulated](docs/figures/synthetic_queue.png)

---

## Benchmarks

`python scripts/run_benchmarks.py` on an Intel Xeon @ 2.30 GHz, 4 cores, g++ 13.3, `-O3`, Python 3.13. Google Benchmark, median of 3 repetitions of at least 1 s each; an item is one message or one event. Copied from [`results/benchmarks.md`](results/benchmarks.md):

| Benchmark | Time / iteration | Throughput |
|---|---:|---:|
| `BM_AddCancel/1000` (add + cancel, 1,000 live orders) | 86 ns | 23.56 M items/s |
| `BM_AddCancel/100000` (add + cancel, 100,000 live orders) | 203 ns | 9.88 M items/s |
| `BM_ExecuteFront` | 300 ns | 6.71 M items/s |
| `BM_MatchMarketOrder` | 504 ns | 7.98 M items/s |
| `BM_Replay/0` (book only) | 7.40 ms | 15.76 M items/s |
| `BM_Replay/1` (book + 96-byte tape) | 9.06 ms | 12.87 M items/s |
| `BM_ItchDecode` | 3.23 ms | 94.09 M items/s, 2.69 GiB/s |
| `BM_HawkesLoglik/0` (value) | 5.39 ms | 6.80 M items/s |
| `BM_HawkesLoglik/1` (value + gradient) | 5.84 ms | 6.28 M items/s |
| `BM_HawkesSimulate` | 4.06 ms | 4.50 M items/s |
| `BM_GridFeatures` (10-level grid + OFI) | 18.21 ms | 6.44 M items/s |
| `BM_SumExpLoglik/0` (6 decays, value) | 0.72 ms | 8.79 M items/s |
| `BM_SumExpLoglik/1` (6 decays, value + gradient) | 0.82 ms | 7.66 M items/s |

Per-message `apply()` latency on the real ITCH streams, measured with `steady_clock` around each message (tape on):

| Stream | Messages | p50 | p90 | p99 | p99.9 | max |
|---|---:|---:|---:|---:|---:|---:|
| AAPL 30 Jul | 1,315,842 | 228 ns | 371 ns | 1,212 ns | 5,361 ns | 291.3 µs |
| MSFT 30 Jul | 1,211,420 | 225 ns | 353 ns | 726 ns | 2,581 ns | 574.5 µs |
| INTC 30 Jul | 815,481 | 239 ns | 389 ns | 705 ns | 3,069 ns | 386.0 µs |
| CSCO 30 Jul | 541,311 | 227 ns | 393 ns | 2,861 ns | 3,336 ns | 727.6 µs |
| AAPL 30 Aug | 1,203,774 | 243 ns | 434 ns | 1,360 ns | 6,384 ns | 284.6 µs |
| MSFT 30 Aug | 1,560,585 | 246 ns | 378 ns | 601 ns | 3,301 ns | 440.7 µs |
| INTC 30 Aug | 973,547 | 229 ns | 371 ns | 601 ns | 2,756 ns | 854.3 µs |
| CSCO 30 Aug | 726,845 | 223 ns | 343 ns | 528 ns | 1,474 ns | 105.3 µs |
| simulated, 1,800 s, seed 42 | 115,926 | 136 ns | 247 ns | 431 ns | 560 ns | 46.0 µs |

- 6-d Hawkes log-likelihood on 7,425 events: C++ 1.06 ms against a vectorised NumPy implementation at 15 ms (14×), agreeing to 1.8e−12.
- `MatchingEngine.submit_limit` called from Python: 390 ns per call, including building the fills list.
- `tickforge.replay` from Python with the full tape: 5.4 M events/s.
- Replaying a full real AAPL day (1.3 M messages) with the tape takes 0.38 s.

Real messages cost more than simulated ones at the median and much more in the tail; the cause has not been profiled. The latency numbers include the clock read itself, and the maxima are single outliers (page faults and scheduling on a shared VM). Google Benchmark prints "Library was built as DEBUG"; that refers to the distribution's prebuilt `libbenchmark`, not to tickforge, which is built in Release.

---

## Correctness: invariants and tests

**C++ (GoogleTest, 57 tests)**, run in CI on gcc 13, clang 18, AppleClang (GitHub's latest macOS runner) and under ASan + UBSan:

- **Differential tests.** 20 random seeds of add/execute/cancel/replace sequences against a naive vector-based book; 30 seeds of random limit and market orders against a linear-scan reference matching engine, checking every fill and the conservation identity *submitted = resting + 2·traded + cancelled*.
- **ITCH.** Message lengths against the specification, big-endian field decoding, encode/decode round trips for every message type, truncated input rejected, and a 60,000-message gzip file with symbol filtering.
- **Replay invariants.** Queue position resolved on the tape, replace emitted as out/in, anomalies counted rather than hidden, and a simulated stream that must be fully clean (no unknown ids, over-executions, executions away from the best price or the front of the queue, crossed books or timestamps going backwards).
- **Features.** Level-1 OFI against its definition computed by hand, and grid snapshots against the book's own snapshots.
- **Hawkes.** Ozaki recursion against the $O(N^2)$ brute-force likelihood, gradient against finite differences, simulated mean rate against $(I - \alpha/\beta)^{-1}\mu$, compensator increments passing KS against Exp(1) while a Poisson model is rejected, determinism under a seed. The sum-of-exponentials version is tested the same way and must reduce to the exponential kernel with one decay.
- **Queue-reactive model.** Parameter validation, determinism, the mid moving by whole ticks and telescoping, volatility rising with the market-order rate, and the role-split refill pools.
- **Backtest.** A virtual order cannot fill until the queue ahead has traded; latency delays activation; **no look-ahead**: splicing a different future onto the stream after time $t$ leaves every decision and fill before $t$ unchanged; the accounting identity holds and inventory stays within its limit (plus one lot for orders already in flight); the micro-price policy with an all-zero table reproduces GLFT exactly, and the adverse-selection guard pulls the threatened side.
- **Quoting.** Avellaneda-Stoikov spread formula and skew, GLFT symmetry and its risk-neutral limit.
- **Queue-aware maker.** An order fills only after the shares ahead of it trade, a hidden print fills it only strictly through its price, it can still fill while its cancel is in flight, deeper orders keep their place when the touch moves, inventory never passes its cap, sales pay SEC and FINRA fees and earn the rebate, and markouts use the mid 1 s and 10 s later.

**Python (pytest, 841 tests)**, on Python 3.10, 3.12 and 3.13:

- dtype layout against the C++ structs; maximum-likelihood recovery of known parameters in 1, 2 and 3 dimensions, for exponential and sum-of-exponentials kernels; the time-rescaling test; a Monte Carlo check that the mean count error shrinks like $1/\sqrt{n}$; the 6-d fit on a replayed tape.
- OFI and grid state computed by hand; OFI explaining simulated mid changes; the micro-price being odd in the imbalance; the sign ACF of a Markov chain against its closed form; the propagator recovering a known transient kernel; TSRV removing i.i.d. noise; Kaplan-Meier and Aalen-Johansen against hand calculations; the power-law fit staying unbiased on a noisy tail; transient-impact schedules (TWAP under constant impact, positive-definite kernels).
- **No look-ahead in the forecasting features**: changing the book after row $t$ leaves every feature at or before $t$ unchanged.
- Exact GLFT against the closed form and the finite-horizon solution converging to the stationary one; Almgren-Chriss (zero risk aversion is TWAP, the frontier trades cost for variance, integer rounding keeps the total); no look-ahead through the Python API; P&L attribution summing to the reported P&L.
- The maker's record layout against C++, the SEC fee rate switching on its published dates, and P&L rising exactly with the rebate times volume.
- `tf_scan` on a hand-built ITCH day: the stock directory, imbalance messages with the book 1 ms and 100 ms later, the cross with the book before it, and signed volume in the snapshots; round 2's fees, trade walk, qualifying rule and auction trade arithmetic.
- Round 3: reading the French library's files (zip or CSV, value-weighted block only), the holding engine's timing, trading costs and borrow fee, Newey-West t-statistics, the pass rule, and **no look-ahead**: changing returns after day $t$ changes no net return on or before $t$ for any round 3 idea.
- The non-US test: reading French's country files (first table only, missing values), scaling K from 10 of 49, trading costs, and **no look-ahead**: changing returns after month $t$ leaves the weights chosen at $t$ unchanged.
- Round 4: reading the regional factor files and keeping only common days, per-factor trading and holding costs, grid sizes, and **no look-ahead** for all four ideas, including a check that US-led timing never uses the US return of the decision day.
- The fund test: reading Yahoo's chart files by exchange date, aligning the two funds, the gate switching off after a three-year fall, trading and borrow costs, and **no look-ahead**: changing prices after day $t$ changes no return on or before $t$.
- Round 5: reading Yahoo's daily bars, stale opens and data errors, holidays that need both Nifty and Sensex to be shut, the move of monthly expiry from Thursday to Tuesday, S&P 500 returns used only from earlier dates, the Indian charges and carry on a one-day trade, the Monday-close rule holding only Tuesday's return, and **no look-ahead** for every grid point of all fourteen ideas.
- Round 6: carrying a missing close forward for at most five days, data errors, the dollar-rupee rate used only from earlier dates, delivery charges, the two-day wait between a signal and the holding, switching sectors without touching the hedge, the futures roll at expiry, and **no look-ahead** for every grid point of all eight ideas.
- Round 7: reading both NSE bhavcopy formats, picking the monthly contract among weeklies, straddle and strangle strikes, every option charge, implied volatility, a delta hedge that earns nothing when the price never moves, and returns that use only the entry day's prices and the expiry close.
- Round 8: reading NSE's share files with and without ISINs and its delivery files, Yahoo's split events applied near their date, a new ISIN after a split continuing the same stock, the universe's history and traded-value rules, ETFs left out, ties broken by ISIN, momentum skipping the latest month, a drifting basket, the delisting loss, a hedge that never counts futures carry as gain, and **no look-ahead** for every grid point of all six ideas.
- Round 9: reading Nifty and Bank Nifty options from both bhavcopy formats, expiries counted only if they traded on their own day, the monthly contract listed on the entry day, a weekly re-dated for a holiday, weekly periods that skip long gaps, a hedge and straddle that match round 7's exactly, a missing close skipping its period, Bank Nifty's lot size, and weekly returns added up within a month.
- Round 10: reading stock futures and options from both bhavcopy formats, expiries and periods, a corporate action replaced by the share's move and an unmatched jump zeroed, implied volatility round trips, each signal's direction, ties and thin months in the long-short book, costs on every buy and sale, no look-ahead, and matching futures to shares by each day's symbol.
- Round 11: the reversal score is minus the move and filters on open interest, the fixed rule is exactly round 10's build-up turned around, the bar of 66 tests, and the fixed rule frozen as written while others need to qualify.
- Round 12: reading stock options of one expiry from both bhavcopy formats, the at-the-money pair needing both legs traded, exit prices from the close, then the settlement price, then the future, exiting the day before expiry, short and long straddles mirroring each other less costs, the hedge offsetting a move in the future, a corporate action skipping the stock, and the bar of 69 tests.
- Round 13: the last trading day of each calendar week, a weekly hedge set once inside one week and costing less than a daily one, no hedge earning and costing nothing while the option legs stay the same, and the bar of 71 tests.
- Round 14: reading each group's index-futures positions from NSE's file, signals that use only files dated before the trading day, each idea's direction in both modes, weekly positions set from the right file, and the bar of 74 tests.
- Round 15: beta as the slope on the Nifty future using only days up to the signal day, the lottery and steady-winner scores and their minimum days, and the bar of 77 tests.
- Round 16: shrunk betas, each side's size and its costs, a negative beta floored, a period with too few stocks skipped, and the bar of 78 tests.
- Round 17: monthly returns and which months count, the same month a year and five years back, same month less the other months, no score looking past the signal month end, months with too few scores not traded, and the bar of 80 tests.
- Round 18: the volume ratio against the 120 days before, the closes both windows need, no score looking past the month end, and the bar of 82 tests.
- Round 19: the volume ratio on a stock future's own share, the days it skips and the priced days it needs, and the bar of 83 tests.
- Round 20: the lowest scores among stocks that can be held, the Nifty leg and both costs, a period with too few stocks held flat, and the bar of 84 tests.
- Round 21: the mean moon's age against four eclipses, the positions in each mode, and the bar of 85 tests.
- Round 22: the frozen rule taking round 21's beta for its own setting, and the bar of 86 tests.
- Round 23: information discreteness for steady, jumpy and losing shares, the top-half filter, the closes it needs, no score looking past the month end, and the bar of 87 tests.
- Round 24: the winners score as last month's return, and the bar of 88 tests.
- Round 25: companions chosen by correlation, the gap to them, the priced days a share and a companion need, and the bar of 89 tests.
- Round 26: the delivery score's two windows, the figures it needs, its history taken from round 8's longer calendar, and the bar of 90 tests.
- Round 27: the frozen rule taking round 26's beta for its own setting, and the bar of 91 tests.
- Round 28: overnight moves from both share-file formats, the EQ row preferred, the 20-day sum and the days it needs, and the bar of 92 tests.
- Round 29: rollover as the later contracts' share of open interest, the 3 earlier expiries it needs, and the bar of 93 tests.
- Round 30: the illiquidity score on a made-up share, the 200 traded days it needs, and the bar of 94 tests.
- Round 31: the price over its 250-day high on a made-up share, days with no return, the 200 days it needs, and the bar of 95 tests.
- Round 32: the far expiry skipping the near one, implied volatility recovered from a priced chain with a leg that did not trade, the most inverted K needing 4K ranked, and the bar of 96 tests.
- Round 33: the Fed's yearly and calendar page formats (cross-month meetings, calls, notation votes, unscheduled and cancelled meetings), mapping a weekend announcement back to Friday, the hold window, and the bar of 97 tests.
- Round 34: reading the RBI's dated entries, which titles count, merging entries under 8 days apart, the last close before an announcement, the financial year, and the bar of 98 tests.
- Round 35: finding the Nifty 50's section in a notice under its old and new names, the effective date (also split over lines), the table of additions with its header split over three lines, merging a share announced twice, matching old names to symbols, dropping additions that cannot be placed, the book's returns and costs, and the bar of 99 tests.
- Round 36: reading the ban list's header in its old and new date forms and its NIL days, entries against the last list read, placing entries and dropping those that cannot be placed, the fall filter, and the bar of 100 tests.
- Round 37: reading only the Nifty 50's exclusions, merging a share announced twice, placing deletions with their exit days, dropping a share that stops trading under its own reason, and the bar of 101 tests.
- Round 38: the score over months t−35 to t−12, too few valid months, no look-ahead into the skipped year, picking the biggest losers, months with fewer than 2N scores left untraded, and the bar of 102 tests.
- Round 39: the score is round 38's flipped, picking the biggest winners, months with fewer than 2N scores left untraded, and the bar of 103 tests.
- Round 40: finding the ex-date by round 8's rule, the universe at the month end before, events too late for their exit, the delisting loss charged on the sixth day after the last close, and the bar of 104 tests.
- Round 41: the score as the log of the future over its share, the ±5% mismatch rule and the data check's counts. Round 42: the reversed score, the futures-only returns with their fallback for split adjustments, and the pass needing both.
- Round 43: reading the futures' rupees traded from both file formats, and the score over its window, with the share days it needs.
- Round 44: the gap read on the entry day, not the expiry day, with its sign reversed, and the data check on the entry days.
- Round 45: finding the Next 50's section under its old and new names, leaving out shares that leave the Nifty 50 in the same notice, merging a share announced twice, and the bar of 109 tests.
- Round 46: the score as the intercept over the residuals' standard deviation, that the market's share of a return does not count, the skipped month, too few days in the window, and the bar of 110 tests.
- Round 47: the window ending a month before the signal, that later days do not change the score, that beta does not count, too few days, and the bar of 111 tests.
- Round 48: forming the closest pairs only from shares with a future, opening the day after the gap and closing the day after the cross, closing when a share loses its future, the costs at opening, closing and each roll, and the bar of 112 tests.
- Round 49: the reversal score's beta from the window before the last 21 days, the residual sum over those days, the score unchanged by a share's beta, the gaps it allows, and the bar of 113 tests.
- Round 50: the average of ranks over complete rows only, shared ranks for ties, a score's scale not mattering, and the bar of 114 tests.
- Round 51: one trade a week entered the day before expiry, long gaps left out, premium less settlement less costs, a missing price or close leaving a week unpriced, weeks summed within a month, both indices averaged, and the bar of 115 tests.
- Round 52: the momentum window skipping the latest month, the history it needs, missing days, and the bar of 116 tests.
- Round 53: the rotation holding only signals whose past sum is above zero, holding nothing when none is, and the bar of 117 tests.
- Round 54: reading Yahoo's ex-dividend dates in India's time zone, telling no history from no dividends, the expected payers a year (and two) earlier, and the bar of 118 tests.
- Round 55: centred ranks over complete rows, regression slopes recovering a linear rule, weights from earlier periods only after the warm-up, and the bar of 119 tests.
- Round 56: picking only ETFs that beat cash, missed splits replaced by the index, closes carried over missing days, the book's costs and cash, and the bar of 120 tests.
- Round 57: max pain against a brute-force sum, both F&O file formats, the trade's direction, threshold and costs, and the bar of 121 tests.
- Round 58: the reversed trade's sign and costs, unpriced trades left out, and the frozen setting and bar of 122 tests.
- Round 59: stock option rows of the coming expiry in both F&O file formats, max pain needing strikes on both sides, the book's direction and costs, and the bar of 123 tests.
- Round 60: the book buys shares with max pain below, skips thin months, and the bar of 124 tests.
- Round 61: the look-back needs every day, the corporate-action rule on the last day, the book buys winners, and the bar of 125 tests.
- Round 62: inverse-volatility weights add up to 1, a missing part adds nothing to a month, the correlations, and the bar of 126 tests.
- Paper record: weekdays and month ends, a month counts only when all four parts have finished it, NSE's previous close for share returns, and the context cut at a day keeps only what was known that day.
- Ten tests run on the real AAPL, MSFT, INTC and CSCO streams: the invariant audit for both days, and the maker's inventory cap on a full day. They are skipped until `make data-study` has run.
- Round 63: the month's change in at-the-money call and put volatility, nothing on the first expiry day, and the bar of 127 tests.
- Round 64: realised volatility needs 80% of its days, and the bar of 128 tests.
- Round 65: a share that only follows the market has no idiosyncratic volatility, the score buys the calm, and the bar of 129 tests.
- Round 66: the 52-week-high score is one at a new high and needs a year of returns, and the bar of 132 tests.
- Round 67: carry's direction is set by the plan, not fitted, and the bar of 134 tests.
- Round 68: steady winners score above jumpy ones, the put-call direction is fixed, and the bar of 136 tests.
- Round 69: the seasonal score averages the same month of past years, long-term reversal needs three years, and the bar of 138 tests.
- Round 70: the volume shock is the recent week over the usual, open-interest growth runs from the last expiry day, and the bar of 140 tests.
- Round 71: residual momentum sees steady gains beyond the market, intermediate momentum ignores the last six months, and the bar of 142 tests.
- Round 72: downside beta reads only the market's down days, a convex share has positive coskewness, and the bar of 144 tests.
- Round 73: the spread compares the near and next contracts fixed the day before, a year is needed, and the bar of 145 tests.
- Round 74: acceleration compares the last half year with the one before, a lottery-like share scores lower, and the bar of 147 tests.
- Round 75: churn is trading over open interest, news-day drift sums returns on heavy days only, and the bar of 149 tests.
- Round 76: the score is the next-expiry future's price, and the bar of 150 tests.
- Round 77: parsing index futures and option totals, the roll at expiry settling at the settlement price, next-close positions, the build-up reading and costs at changes and rolls.
- Round 78: scores that need every day of the lookback, losers bought from the next close, flat with too few names, costs on trades and rolls, and betas from earlier days only.
- Round 79: reading index futures by participant, the file names, clients read the other way, and changes against k days earlier.
- Round 80: following clients is long when their share rises above its median, and the bar of 159 tests.
- Round 81: reading option notional in both file formats, and scores that buy the least option and put trading.
- Round 82: delay near zero for a prompt stock and high for a slow one, and R² of an exact fit.
- Round 83: entrants first seen after March 2010 and inside the window, and months counted back across the year.
- Round 84: the reading compared with its trailing median, on F&O days only.
- Round 85: parsing only traded Nifty options, and readings that recover a known skew and term structure.
- Round 86: signals that use only US closes dated before the Indian day.
- Round 87: signed rollover read on the day before expiry, and build-up kept only where open interest rose.
- Round 88: ranks scaled with missing scores at zero, and predictions learned only from earlier periods.
- Round 89: the score sums the last ten days and needs every one of them.
- Round 90: a rich premium is sold and a cheap one bought.
- Round 91: the average correlation matches the mean of the pairwise correlations.
- Round 92: the score is minus the log of open interest value over share trading.
- Round 93: parsing the equity column of NSDL's pages, and each month read on the third F&O day of the next.
- Round 94: totals that keep Indian actors and weight tone by articles, and high conflict sold.
- Round 95: the bar and grid, and the fit and test windows.
- Round 96: the bar, page-view windows that end the day before the signal, and both scores.
- Round 97: the bar, article-weighted tone from days before the signal, and little news only for names seen before.
- Round 98: the bar, percentile ranks and the average over at least two parts.
- Round 99: the bar, and the news flag against the year's median 30-day count.
- Round 100: the bar and grid.
- Round 101: the bar, and group joins counted only from the day control passed.
- Round 102: the bar, and round 10's option rows in round 12's layout.
- Round 103: the bar, the trailing dividend yield with its stale-price limit, and Yahoo's dividend layout.
- Round 104: the bar, the 12-month window, links of 3 or more articles without double-listed companies, and the weighted linked return.
- Round 105: the bar, reading options and futures from a day file, a flat night's premium, and no trade without a next-day open.
- Round 106: the bar, and which nights span 3 or more calendar days.
- Round 107: the bar, the straddle volatility read from a day file, and the volatility of volatility's 15-value minimum.
- Round 108: the bar, and dividend growth across the two years before a day.
- Round 109: the bar, the strangle's strikes, and the legs' delta signs.
- Round 110: the bar, and the article-weighted tone of the 30 days before a day.
- Round 111: the bar, and the share of a company's news that names a regulator or investigator.
- Round 112: the bar, and the share of option contracts in out-of-the-money calls.
- Round 113: the bar, and a volatility's rank within its own year.
- Round 114: the bar, which days are expiry days, and the straddle's premium less its settlement value.
- Round 115: the bar, settlement against the index close, and the two indexes averaged by month.
- Round 116: the bar, quiet blocks weighing more, and the 15-day minimum in each block.
- Round 117: the bar, the last whole month, and a share's distinct links and their articles.
- Round 118: the bar.
- Round 119: the bar, the strangle's strikes near the width, and settlement against the index.
- Round 120: the bar, which shares a window of news days flags, and each idea's side.
- Round 121: the bar, the quiet spell an event needs, and which periods' events are held.
- Round 122: the bar, reading the index option columns and the bullish share, and the client signal's sign.
- Round 123: the bar, and the past straddle score's window and minimum count.
- Round 124: the bar, the trade's costs, and which dividends are added.
- Round 125: the bar, and how the buffer keeps or drops held names.
- Round 126: the bar, and a stock's average pairwise correlation over the days each pair shares.
- Round 127: the bar, and loading order-win counts into round 120's layout.
- Round 128: the bar, and which side a share with both kinds of news goes on.
- Round 129: the bar and its windows.
- Round 130: the bar, and reading the news into round 120's layout.
- Round 131: the bar, what counts as a negative daytime reversal, and the abnormal frequency against the blocks before.
- Round 132: the bar, reading trades from the share files, and the change in average trade size.
- Round 133: the bar, the moving-average ratios, and forecasts that use only past spans.
- Round 134: the bar, and scoring only drifting shares.
- Round 135: the bar, ETF costs, which securities count as Nifty trackers, and the discount measure.
- Round 136: the bar, open interest read from both F&O file formats, and growth counted only in later expiries.
- Round 137: the bar, entries with a 60-day gap and renames dropped, and the entry window.
- Round 138: the bar, the Hill estimator, and readings that use earlier months and trade two closes later.
- Round 139: the bar, and round 138's readings reversed.
- Round 140: the bar, and option activity as option over futures open interest.
- Round 141: the bar.
- Round 142: the bar, and option activity counted only in later contracts.
- Round 143: the bar.
- Round 144: the bar, and article-weighted tone over the 90-day window.
- Round 145: the bar, results dates from bursts of news, and the announcement window.
- Round 146: the bar, and peers' momentum with the stock left out.
- Round 147: the bar, and readings against earlier days only.
- Round 148: the bar, and the sign-volume score's weights.
- Round 149: the bar, the midpoint gap and the 21-day window's minimum.
- Round 150: the bar, and the VIX coefficient on a made-up regression.
- Round 151: the bar, and the sign of the salience measure after one standout gain or loss.
- Round 152: the bar, and the dispersion of monthly returns with its minimums.
- Round 153: the bar, and the anchor score at and below a record.
- Round 154: the bar, and the busy-month share with its minimums.
- Round 155: the bar, the market illiquidity innovation and the regression coefficient.
- Round 156: the bar.
- Round 157: the bar, the last-to-close gap and both share-file formats.
- Round 158: the bar, and the activity trend with its minimums.
- Round 159: the bar, the rupee moves dated only from earlier closes, and the exposure coefficient.
- Round 160: the bar and the fit and test years.
- Round 161: the bar, and the event score with its threshold and timing.
- Round 162: the bar.
- Round 163: the bar, and the largest abnormal trading day.
- Round 164: the bar.
- Round 165: the bar, the monthly EPU share and the 12 months the median needs.
- Round 166: the bar.
- Round 167: the bar, the beta slope and residuals that carry no beta.
- Round 168: the bar, and the kurtosis on two made-up series.
- Round 169: the bar, and the ratio's response to more call open interest.
- Round 170: the bar, centred ranks with ties, and the three-of-four rule.
- Round 171: the bar.
- Round 172: the bar, and momentum that skips the last month.
- Round 173: the bar, and side weights that balance beta.
- Round 174: the bar, and a stock that ran ahead of its made-up group.
- Round 175: the bar, the rupee-weighted delivery share and the 24-month median.
- Round 176: the bar, and turnover over EQ shares only.
- Round 177: the bar, and the average skewness with its minimum count.
- Round 178: the bar, and the average variance with its minimum count.
- Round 179: the bar, and the daytime return from both share-file formats.
- Round 180: the bar, and the overnight sum with its minimum days.
- Round 181: the bar, and DIIs' net position share.
- Round 182: the bar, and reading the stock futures columns of the participant files.
- Round 183: the bar, and reading NSDL's daily FPI pages.
- Round 184: the bar, and picking the biggest losers.
- Round 185: the bar, spotting a locked close, and skipping a purchase on a locked day.
- Round 186: the bar, and the equal-weighted book with and without costs.
- Round 187: the bar, and a purchase on a locked lower close with the sale waiting for an unlocked one.
- Round 188: the bar, the sorted features, the regression slopes, and the 36-month minimum for weights.
- Round 189: the bar, and calm and frothy readings against the 24-month median.
- Round 190: the bar, the faded readings, and months with no position in force.
- Round 191: the bar, the three-state reading, and when a reading's position starts.
- Round 192: the bar, and the three-year window that leaves out the last year.
- Round 193: the bar, fearful and calm readings, and counting days across a month end.
- Round 194: the bar, and reading the price of the period's own contract.
- Round 195: the bar, a Supertrend flip on a break, and bad days carrying the trend.
- Round 196: the bar, the 2-day RSI, and the in-out state held between thresholds.
- Round 197: the bar, and scores measured against group peers.
- Round 198: the bar, and the breadth reading with its floor on counted share-days.
- Round 199: the bar, the lower floor, and broad and narrow readings.
- Round 200: the bar, the 5-day hold, and picking the quarter's losers.
- Round 201: the bar, the month's last file day, and picking the contract that runs past the sale.
- Round 202: the bar, N and the holding grid.
- Round 203: the bar, and the quarter's last file days.
- Round 204: the bar, and reading debt flows from NSDL's old and new page layouts.
- Round 205: the bar, reading primary-market flows, and light and heavy readings.
- Round 206: the bar, the daily cap, and reading symbols and ISINs from both file formats.
- Round 207: the bar, and reading NSDL's rupee rate.
- Round 208: the bar, implied correlation from known volatilities, and summing futures open interest.
- Round 209: the bar, and carrying a reading over days with no file.
- Round 210: the bar, the book's side, reading the news file, and the query's dates and words.
- Round 211: the bar, the 90-day market tone, the readings' direction, the summed test-year file, and its query.
- Round 212: the bar, the stale-close limit, and India's dollar return against EEM's.
- Round 213: the bar, and turning round 212's readings.
- Round 214: the bar, the stale-close rule, and the steep-curve readings.
- Round 215: the bar, and the three-month comparison of the ratio.
- Round 216: the bar, the three-month comparison, and reading Yahoo's adjusted closes.
- Round 217: the bar, the book's side, reading the news file, and the query's dates and words.
- Round 218: the bar, the book's side, turning BigQuery's per-expiry flags into dated articles, and the flags query.
- Round 219: the bar, and the risk reversal's payoff.
- Round 220: the bar, and the charges on an option leg closed before expiry.
- Round 221: the bar, and the spread's payoff with the back month's own strike.
- Round 222: the bar, prospect theory value, its weights, and the monthly returns behind it.
- Round 223: the bar, and the quarterly risk reversal's payoff.
- Round 224: the bar, reading Bank Nifty options from round 7's files, and settling on the Bank Nifty's close.
- Round 225: the bar, picking each quarter's results day, and predicting results inside a period.
- Round 226: the bar, and joining the two halves beyond their own markets.
- Round 227: the bar, dating NSDL's pages, reading UTF-16 pages, and reading a two-fortnight report.
- Round 228: the bar and the fit years.
- Round 229: the bar, and weighting each sleeve beyond its own market.
- Round 230: the bar, and reading the debt sub-total from NSDL's daily page.
- Round 231: the bar, the weekly reading's days, and selling after a rise in views.
- Round 232: the bar, and the calendar sign for the following month.
- Round 233: the bar.
- Round 234: the bar and the grid.
- Round 235: the bar and the grid.
- Round 236: the bar and the grid.
- Round 237: the bar and the grid.
- Round 238: the bar and the grid.
- Round 239: the bar and the grid.
- Round 240: the bar and the grid.
- Round 241: the bar, the book's side, and the query's window and words.
- Round 242: the bar, the book's side, and the query's window and words.
- Round 243: the bar, the book's side, and the query's window and words.
- Round 244: the bar, the book's side, and the query's window and words.
- Round 245: the bar, the book's side, and the query's window and words.
- Round 246: the bar, the book's side, and the query's window and words.
- Round 247: the bar, the entry and exit days, the off-cycle meetings and the empty months.
- Round 248: the bar, the grid and the shares left out.
- Round 249: the bar, the entry and exit days and the empty months.
- Round 250: the bar, the costs, the ranks, the book and that the model trains only on earlier target days.
- Rounds 251 to 253: the bars, the futures costs, the nearest contract, the filled days, the month ends and the beta.
- Round 250's paper record: the costs, the measures and the start dates match the research code.
- Rounds 255 to 260: the bars, stop fills only after a near-side open, the indicators, the two-day lag of the book and the signals.

Static checks: `ruff` (lint and format) and `mypy --strict` over the package, tests and scripts.

---

## Data

**Real data: Nasdaq TotalView-ITCH 5.0.** Nasdaq publishes full-day sample files at `https://emi.nasdaq.com/ITCH/Nasdaq%20ITCH/`. `make data-study` (or `python -m tickforge.data all --date 07302019 --symbols AAPL MSFT INTC CSCO`, then the same for `08302019`) downloads each day with resume support, checks it, and extracts the chosen symbols to `data/<date>_<SYMBOL>.tfev` with `tf_extract`. The downloads are 3.66 GB and 4.08 GB. `make data-strategy` adds the five strategy test days (30 Oct 2019, 30 Dec 2019, 30 Jan 2020, 30 Jan 2019, 27 Mar 2019; about 23 GB). Nasdaq does not publish checksums for these files, so [`data.py`](python/tickforge/data.py) checks the MD5 recorded when this study was run (`8744aba2…` for 30 Jul, `5c8db179…` for 30 Aug, and one for each test day), and would use a published checksum if one appeared. Raw data and extracted files are never committed (`.gitignore`); only derived figures and statistics are.

**Simulated data.** `SyntheticMarket` draws event times from the 6-d Hawkes process by Ogata thinning and turns each event into an order on a real `MatchingEngine`: limit orders improve the touch with probability 0.4 or join at a geometric depth, market orders have geometric size and sweep the book, cancels pick a resting order near the touch. All parameters are in `flow.py` and `core.py` and mirrored in `cpp/tests/test_helpers.hpp`; a seed fully determines the stream.

**Daily data (round 3).** `make data-french` downloads three files from Kenneth French's data library: the daily Fama-French three factors, the momentum factor and the 49 industry portfolios. Their md5s at download are in [`results/round3/source_md5.json`](results/round3/source_md5.json); the library updates them monthly, so a later download will differ slightly. They are not committed.

**Country data (non-US test).** `make data-intl` downloads `F-F_International_Countries.zip` from the same library to `data/french/intl/`. Its md5 at download is in [`results/intl/countries_test.json`](results/intl/countries_test.json). It is not committed.

**Regional factors (round 4).** `make data-regions` downloads the daily five factors and momentum factor for Europe, Japan, Asia Pacific ex Japan and North America from the same library to `data/french/regions/`. Their md5s at download are in [`results/round4/source_md5.json`](results/round4/source_md5.json). They are not committed.

**Fund prices (fund test).** `make data-funds` downloads daily prices for IMTM and EFA from Yahoo Finance's chart service to `data/funds/`. The test uses the closes adjusted for dividends and splits. Their md5s at download are in [`results/fund/fund_test.json`](results/fund/fund_test.json). They are not committed.

**Indian prices (round 5).** `make data-india` downloads daily bars for Nifty 50, Nifty Bank, Sensex, India VIX and the S&P 500 from Yahoo Finance's chart service to `data/india/`. They were downloaded on 17 Dec 2026 before India's close, so the data ends on 16 Dec. Their md5s are in [`results/round5/source_md5.json`](results/round5/source_md5.json). They are not committed.

**Indian sector prices (round 6).** `make data-india6` downloads daily closes for nine NSE sector indices, Nifty Midcap 50, Nifty Next 50 and the dollar-rupee rate from Yahoo Finance's chart service to `data/india6/`. Yahoo has no daily history for Nifty Media, so it was dropped before the fit. The data are cut at 16 Dec 2026. Their md5s are in [`results/round6/source_md5.json`](results/round6/source_md5.json). They are not committed.

**NSE option prices (round 7).** `make data-nseopt` downloads NSE's daily F&O bhavcopy file for each round 7 entry day (429 files, old format to July 2024, NSE's new format after) to `data/nseopt/`. Only traded Nifty index options with a positive close are used. Their md5s are in [`results/round7/source_md5.json`](results/round7/source_md5.json). They are not committed.

**NSE share and delivery files (round 8).** `make data-nsecm` downloads NSE's daily cash-market bhavcopy (old format to July 2024, NSE's new format after) and its daily delivery file (MTO) for every trading day from October 2007 to `data/nsecm/`, 9,424 files, then split and bonus events for every stock that is ever in the universe from Yahoo Finance's chart service. Their md5s are in [`results/round8/source_md5.json`](results/round8/source_md5.json) and [`results/round8/splits_md5.json`](results/round8/splits_md5.json). They are not committed.

**NSE F&O files (round 9).** `make data-nsefo` downloads NSE's daily F&O bhavcopy for every trading day from 1 May 2016 to 16 Dec 2026 to `data/nsefo/`, reusing round 7's files where they exist: 2,620 days, one missing (30 Mar 2021). Only traded Nifty and Bank Nifty index options with a positive close are used. Their md5s are in [`results/round9/source_md5.json`](results/round9/source_md5.json). They are not committed.

**Stock futures and options (round 10).** Round 10 downloads nothing new. `make round10` reads every stock future, and the stock options on each monthly expiry day, from round 9's F&O files, and uses round 8's share files to check futures moves. It caches them in `data/nsefo/stocks.pkl` and `data/nsefo/cash10.pkl`, which are not committed.

**Round 11** reads round 10's cache and downloads nothing.

**Stock options (round 12).** `make round12` reads every stock option of the period expiry from round 9's F&O files on each period's entry and exit days and caches them in `data/nsefo/opts12.pkl`, which is not committed. Nothing new is downloaded.

**Round 13** reads round 12's cache and downloads nothing.

**Participant open interest (round 14).** `make data-nseoi` downloads NSE's daily participant-wise open interest file for every Nifty trading day to `data/nseoi/`. NSE has none before 3 Jan 2012; 3,669 files run to 16 Dec 2026. Their md5s are in [`results/round14/source_md5.json`](results/round14/source_md5.json). They are not committed.

**Round 15** reads round 10's cache and downloads nothing. So does **round 16**. **Round 17** and **round 18** read round 8's share files and download nothing. **Round 19** reads round 8's share files and round 10's cache, and downloads nothing. So does **round 20**. **Round 21** and **round 22** read round 5's Yahoo files and download nothing. **Round 23** and **round 24** read round 8's share files and download nothing. **Round 25** reads round 10's cache and downloads nothing. **Round 26** and **round 27** read round 8's share and delivery files and round 10's cache, and download nothing. So does **round 28**. **Round 29** reads round 10's cache and downloads nothing. **Round 30** reads round 8's share files and round 10's cache, and downloads nothing. So does **round 31**. **Round 32** reads round 9's F&O files and round 10's cache, and downloads nothing. **Round 33** reads round 5's Yahoo files and downloads the Fed's 25 meeting pages (one a year for 1997 to 2020, and the current calendar) from `www.federalreserve.gov`; their md5s are in `results/round33/source_md5.json`. **Round 34** reads round 5's Yahoo files and downloads the RBI's 20 yearly monetary policy pages from `www.rbi.org.in`; their md5s are in `results/round34/source_md5.json`. **Round 35** reads round 8's share files and downloads NSE Indices' press release list and 666 of its notices from `www.niftyindices.com`, read with `pdftotext`; their md5s are in `results/round35/source_md5.json`. **Round 36** reads round 8's share files and downloads NSE's 4,425 daily F&O ban lists from `nsearchives.nseindia.com`; their md5s are in `results/round36/source_md5.json`. **Round 37** reads round 8's share files and round 35's notices, and downloads nothing. **Round 38** and **round 39** read round 8's share files and download nothing. **Round 40** reads round 8's share files and its Yahoo split events, and downloads nothing. **Round 41** and **round 42** read round 10's cache and round 8's share files, and download nothing. **Round 43** rereads round 9's F&O files for the rupees traded in stock futures, keeps them in `data/nsefo/futval43.pkl`, and downloads nothing. **Round 44** reads round 10's cache and round 8's share files, and downloads nothing. **Round 45** reads round 8's share files and round 35's notices, and downloads nothing. **Round 46** reads round 8's share files and downloads nothing. **Round 47** reads round 10's cache and round 8's share files, and downloads nothing. **Round 48** reads round 10's cache and round 8's share files, and downloads nothing. **Round 49** does the same. So does **round 50**. **Round 51** reads round 9's cache of index options and downloads nothing. **Round 52** reads round 10's cache and downloads nothing. **Round 53** reads round 10's cache and round 8's share files, and downloads nothing. **Round 54** reads round 10's cache and downloads Yahoo's dividend events for each of 370 futures symbols from `query1.finance.yahoo.com` into `data/nsefo/dividends/`. **Round 55** reads round 10's cache and round 8's share files, and downloads nothing. **Round 56** downloads Yahoo's daily prices for four ETFs from `query1.finance.yahoo.com` into `data/etf56/`; their md5s are in `results/round56/source_md5.json`. **Round 57** rereads round 9's F&O files for the Nifty's and Bank Nifty's option open interest and futures, keeps them in `data/nsefo/idx57.pkl`, and downloads nothing. **Round 58** uses the same cache. **Round 59** rereads round 9's F&O files for stock option open interest on the 1 and 3 trading days before each monthly expiry, keeps them in `data/nsefo/stockopt59.pkl`, and downloads nothing. **Round 60** uses the same cache. **Round 61** uses only round 10's caches. **Round 62** reads the caches of rounds 10, 12, 56 and 59; its timing check rereads round 9's F&O files for stock option open interest two trading days before each expiry and keeps them in `data/nsefo/stockopt62lag.pkl`. **Round 63** uses only round 10's caches. **Round 64** uses only round 10's caches. **Round 65** uses only round 10's caches. **Round 66** downloads NSE's daily F&O files for January 2010 to April 2016 into `data/nsefo/` (all but 2 days, listed in `results/longfo/download.json`) and keeps round 10's context for 2010 on in `data/nsefo/stocks_long.pkl` and `cash_long.pkl`. **Round 67** uses round 66's caches. **Round 68** uses round 66's caches. **Round 69** uses round 66's caches. **Round 70** uses round 66's caches. **Round 71** uses round 66's caches. **Round 72** uses round 66's caches. **Round 73** uses round 66's caches. **Round 74** uses round 66's caches. **Round 75** uses round 66's caches. **Round 76** uses round 66's caches. **Round 77** rereads the F&O files from 2010 for Nifty and Bank Nifty futures and option open interest, keeps them in `data/nsefo/idx77.pkl`, and downloads nothing. **Round 78** uses round 66's caches. **Round 79** downloads NSE's 3,668 daily participant-wise open interest files from 2012 from `nsearchives.nseindia.com` into `data/participant/`; their md5s are in `results/round79/source_md5.json`. **Round 80** uses round 79's files. **Round 81** rereads the F&O files from 2010 for the notional traded in each stock's calls and puts, keeps it in `data/nsefo/optval81.pkl`, and keeps share turnover for the symbols from 2010 in `data/nsefo/value81_long.pkl`; it downloads nothing. **Round 82** uses round 66's caches and round 81's share turnover. **Round 83** uses round 66's caches. **Round 84** uses round 5's Nifty and India VIX files and round 77's cache. **Round 85** rereads the F&O files from 2010 for Nifty futures and traded Nifty options, keeps them in `data/nsefo/niftyopt85.pkl`, and downloads nothing. **Round 86** downloads Yahoo's daily closes for Brent crude and the US dollar index from `query1.finance.yahoo.com` into `data/macro86/`; their md5s are in `results/round86/source_md5.json`. **Round 87** uses round 66's caches. **Round 88** uses the caches of rounds 66, 81 and 82, and keeps every period's 28 scores in `data/nsefo/feat88.pkl`. **Round 89** uses round 66's caches. **Round 90** uses round 5's index files and round 77's cache. **Round 91** uses round 66's caches and round 77's cache. **Round 92** uses round 66's caches and round 81's share turnover. **Round 93** downloads NSDL's 18 yearly FPI report pages from `www.fpi.nsdl.co.in` into `data/nsdl93/`; their md5s are in `results/round93/source_md5.json`. **Round 94** downloads GDELT 1.0's daily event files from April 2013 from `data.gdeltproject.org`, keeps only each day's totals for events with an Indian actor in `data/gdelt94/daily.json`, and lists the days it could not get in `results/round94/download.json`. **Round 95** downloads Yahoo's daily closes for the US 10-year Treasury yield index from `query1.finance.yahoo.com` into `data/macro95/`; their md5s are in `results/round95/source_md5.json`. **Round 96** queries Google BigQuery's public copy of Wikimedia's page-view dumps (`bigquery-public-data.wikipedia`, CC0) for the daily desktop and mobile English views of each F&O company's article from April 2016 (`scripts/round3/wikibq.py` holds the query; about 0.8 TB scanned a year), keeps them in `data/wiki/`, and reads round 10's cache. **Round 97** queries GDELT's Global Knowledge Graph in Google BigQuery (`gdelt-bq.gdeltv2.gkg_partitioned`; data: the GDELT Project) for the daily article counts and tone of news naming each F&O company from 2015 (`scripts/round3/gdeltbq.py` holds the query; about 40 GB scanned a year), keeps them in `data/gdelt97/`, and reads round 10's cache. **Round 98** uses round 28's overnight cache and the page views and news of rounds 96 and 97, and downloads nothing. **Round 99** uses round 97's news and round 10's cache, and downloads nothing. **Round 100** uses round 96's page views and round 12's option cache, and downloads nothing. **Round 101** uses round 10's cache and a fixed list of business groups, and downloads nothing. **Round 102** rereads round 9's F&O files on expiry days for the far month's stock options, keeps them in `data/nsefo/far102.pkl`, and downloads nothing. **Round 103** downloads Yahoo's daily chart with dividend events for each F&O share from `query1.finance.yahoo.com` into `data/div103/`; their md5s are in `results/round103/source_md5.json`. **Round 104** queries GDELT's Global Knowledge Graph in Google BigQuery (data: the GDELT Project) for the articles naming each pair of round 97's companies each month from 2015 (`scripts/round3/gdeltbq.py pairs` holds the query; about 184 GB scanned in all), keeps them in `data/gdelt104/`, and reads round 10's cache. **Round 105** rereads the F&O day files from May 2016 for Nifty and Bank Nifty options' opens and closes and the index futures, keeps them in `data/nsefo/night105.pkl`, and downloads nothing. **Round 106** uses round 105's cache and downloads nothing. **Round 107** rereads the F&O day files from May 2016 for each share's at-the-money straddle volatility every trading day, keeps them in `data/nsefo/ivol107.pkl`, and downloads nothing. **Round 108** uses round 103's Yahoo files and downloads nothing. **Round 109** uses round 12's option cache and round 10's cache, and downloads nothing. **Round 110** queries GDELT's Global Knowledge Graph in Google BigQuery (data: the GDELT Project) for the daily count and tone of articles naming each of round 97's companies and a rating agency from 2015 (`scripts/round3/gdeltbq.py ratings` holds the query; about 363 GB scanned), keeps them in `data/gdelt110/`, and reads round 10's cache. **Round 111** queries GDELT's Global Knowledge Graph in Google BigQuery (data: the GDELT Project) for each of round 97's companies' daily article count and how many also name a regulator or investigator, from 2015 (`scripts/round3/gdeltbq.py enforce` holds the query; about 184 GB scanned), keeps them in `data/gdelt111/`, and reads round 10's cache. **Round 112** uses round 10's cache and downloads nothing. **Round 113** uses round 107's cache and downloads nothing. **Round 114** uses round 105's cache and downloads nothing. **Round 115** uses round 105's cache and round 5's Nifty and Bank Nifty index files, and downloads nothing. **Round 116** uses round 10's and round 19's caches and downloads nothing. **Round 117** uses round 104's GDELT co-mention counts and round 10's cache, and downloads nothing. **Round 118** uses round 104's GDELT co-mention counts and round 10's cache, and downloads nothing. **Round 119** uses round 105's cache and round 5's index closes, and downloads nothing. **Round 120** queries GDELT's Global Knowledge Graph in Google BigQuery (data: the GDELT Project) for articles naming round 97's companies whose web addresses read as promoter buying, a buyback, or promoter selling or pledging (`scripts/round3/gdeltbq.py corporate` holds the query; about 226 GB scanned for 2015 to 2020 and 143 GB for 2021 to 2026, the second pull kept to the frozen idea), keeps them in `data/gdelt120/`, and reads round 10's cache. **Round 121** uses round 10's cache and downloads nothing. **Round 122** reads round 14's participant files in `data/nseoi/` and rereads the F&O day files for round 77's Nifty future into its own cache, `data/nsefo/idx122.pkl`; it downloads nothing. **Round 123** uses round 12's option cache and round 10's cache, and downloads nothing. **Round 124** uses round 10's cache, round 8's share files and round 103's Yahoo dividend files, and downloads nothing. **Round 125** uses the same files as round 124 and downloads nothing. **Round 126** uses round 10's cache and downloads nothing. **Round 127** queries GDELT's Global Knowledge Graph in Google BigQuery (data: the GDELT Project) for articles naming round 97's companies whose web addresses read as an order or contract win, April 2016 to 2020 (`scripts/round3/gdeltbq.py orders` holds the query; about 180 GB scanned), keeps them in `data/gdelt127/`, and reads round 10's cache. **Round 128** queries GDELT's Global Knowledge Graph in Google BigQuery (data: the GDELT Project) for articles naming round 97's companies whose web addresses read as a broker's upgrade or downgrade, April 2016 to 2020 (`scripts/round3/gdeltbq.py brokers` holds the query; about 180 GB scanned), keeps them in `data/gdelt128/`, and reads round 10's cache. **Round 129** uses round 128's GDELT file and round 10's cache, and downloads nothing. **Round 130** queries GDELT's Global Knowledge Graph in Google BigQuery (data: the GDELT Project) for articles naming round 97's companies whose web addresses read as a bonus issue or a stock split, April 2016 to 2020 (`scripts/round3/gdeltbq.py corpact` holds the query; about 180 GB scanned), keeps them in `data/gdelt130/`, and reads round 10's cache. **Round 131** reads each share's open, close and previous close from NSE's share files already in `data/nsecm/cm/` (2014 on, kept as `data/india/oc131.pkl`) and trades round 10's stock futures. **Round 132** reads each share's rupees traded and number of trades from NSE's share files already in `data/nsecm/cm/` (2014 on, kept as `data/india/trades132.pkl`) and trades round 10's stock futures. **Round 133** reads round 8's split-adjusted share returns (October 2007 on), matched to stock-futures symbols by round 10's matcher on round 8's calendar (kept in `data/india/r133/`), and trades round 10's stock futures. **Round 134** reads round 133's share returns matched to stock-futures symbols and downloads nothing. **Round 135** reads every EQ security's close, previous close and rupees traded from NSE's share files already in `data/nsecm/cm/` (June 2009 on, kept as `data/india/etf135.pkl`) and round 5's Nifty data. **Round 136** reads stock options' open interest from NSE's daily F&O files already in `data/nsefo/` (May 2016 on, kept as `data/nsefo/optoi136.pkl`) and trades round 10's stock futures. **Round 137** reads round 10's cache and the ISINs in NSE's share files already in `data/nsecm/cm/`, and downloads nothing. **Round 138** reads round 8's share returns (October 2007 on) and round 5's Nifty data, and downloads nothing. **Round 139** reuses round 138's data and code, and downloads nothing. **Round 140** reads round 10's cache and round 136's option open interest, and downloads nothing. **Round 141** reuses round 140's data and code, and downloads nothing. **Round 142** reads round 10's cache and round 136's option open interest, and downloads nothing. **Round 143** reuses round 142's data and code, and downloads nothing. **Round 144** queries GDELT's Global Knowledge Graph in Google BigQuery (data: the GDELT Project) for articles naming round 97's companies whose web addresses read as quarterly-results news, with their tone, March 2016 to 2020 (`scripts/round3/gdeltbq.py results` holds the query; about 274 GB scanned), keeps them in `data/gdelt144/`, and reads round 10's cache. **Round 145** reads round 144's GDELT results news and round 10's cache, and downloads nothing. **Round 146** reads round 133's share returns matched to stock-futures symbols and round 10's cache, and downloads nothing. **Round 147** reads NSE's participant-wise open interest files already in `data/nseoi/` (2012 on) and round 5's Nifty data, and downloads nothing. **Round 148** reads round 133's share returns and round 132's rupees traded, and downloads nothing. **Round 149** reads each share's daily high, low and close from the NSE share files already downloaded, and downloads nothing. **Round 150** reads round 133's share returns and round 5's Nifty and India VIX closes, and downloads nothing. **Round 151** reads round 133's share returns and downloads nothing. **Round 152** reads round 8's share panel and round 5's Nifty data, and downloads nothing. **Round 153** reads round 5's Sensex and Nifty data and downloads nothing. **Round 154** reads round 132's rupees traded and downloads nothing. **Round 155** reads round 133's share returns, round 132's rupees traded and round 5's Nifty closes, and downloads nothing. **Round 156** uses round 155's data and downloads nothing. **Round 157** reads each share's last traded price and official close from the NSE share files already downloaded, and downloads nothing. **Round 158** reads round 132's number of trades and downloads nothing. **Round 159** reads round 133's share returns, round 5's Nifty closes and round 6's dollar-rupee closes, and downloads nothing. **Round 160** reads round 8's share panel and downloads nothing. **Round 161** reads round 8's share panel and downloads nothing. **Round 162** uses round 161's data and downloads nothing. **Round 163** reads round 132's rupees traded and round 10's futures, and downloads nothing. **Round 164** reads round 8's share panel and downloads nothing. **Round 165** reads daily counts from GDELT's Global Knowledge Graph in Google BigQuery (`python gdeltbq.py epu 2015-02-18 2026-12-02`, about 2.7 TB scanned, saved as `data/gdelt165/epu.tsv`; data: the GDELT Project) and round 5's Nifty data. **Round 166** reads round 133's share returns, round 132's rupees traded, round 5's Nifty closes and round 10's futures, and downloads nothing. **Round 167** reads round 149's midpoint gaps, round 133's share returns and round 5's Nifty closes, and downloads nothing. **Round 168** reads round 133's share returns and downloads nothing. **Round 169** reads round 10's F&O files and downloads nothing. **Round 170** reuses the data of rounds 146, 148, 158 and 169 and downloads nothing. **Round 171** reuses round 170's data with round 133's share returns and round 5's Nifty closes, and downloads nothing. **Round 172** reads round 133's share returns and round 5's Nifty closes, and downloads nothing. **Round 173** reads round 133's share returns, round 5's Nifty closes and round 10's futures, and downloads nothing. **Round 174** reads round 133's share returns and downloads nothing. **Round 175** reads round 8's share and delivery panel and round 5's Nifty data, and downloads nothing. **Round 176** reads round 8's share panel and round 5's Nifty data, and downloads nothing. **Round 177** reads round 8's share panel and round 5's Nifty data, and downloads nothing. **Round 178** reads round 8's share panel and round 5's Nifty data, and downloads nothing. **Round 179** reads each share's open and close from the NSE share files already downloaded (kept as `data/india/oc179.pkl`), and downloads nothing. **Round 180** reads round 5's Nifty opens and closes and downloads nothing. **Round 181** reads NSE's participant-wise open interest files already in `data/nseoi/` (2012 on) and round 5's Nifty data, and downloads nothing. **Round 182** reads NSE's participant-wise open interest files already in `data/nseoi/` (2012 on) and round 5's Nifty data, and downloads nothing. **Round 183** downloads NSDL's "Daily Trends in FPI Investments" archive from `www.fpi.nsdl.co.in`, one page per month from January 2010 (204 pages, one request every two seconds, md5s in `results/round183/pages.json`, raw pages kept out of the repo), and uses round 5's Nifty data. **Round 184** uses round 8's NSE share files already in `data/` and downloads nothing. **Round 185** reads NSE's daily share files already in `data/nsecm/cm/` (cached as `data/india/lim185.npz`, kept out of the repo) and round 5's Nifty data, and downloads nothing. **Round 186** uses round 185's cache of NSE's daily share files and round 5's Nifty data, and downloads nothing. **Round 187** uses round 185's cache of NSE's daily share files and round 5's Nifty data, and downloads nothing. **Round 188** uses round 8's share files, round 10's futures and round 134's share returns, and downloads nothing. **Round 189** uses round 185's cache of NSE's daily share files and round 5's Nifty data, and downloads nothing. **Round 190** uses round 183's NSDL pages in `data/fpi183/` and round 5's Nifty data, and downloads nothing. **Round 191** uses round 183's NSDL pages in `data/fpi183/` and round 5's Nifty data, and downloads nothing. **Round 192** uses round 10's futures and round 134's share returns, and downloads nothing. **Round 193** downloads the CBOE VIX's daily closes from Yahoo's chart service into `data/vix193/` (kept out of the repo; md5 and address in `results/round193/source.json`), and uses round 5's Nifty data. **Round 194** uses round 10's futures only, and downloads nothing. **Round 195** uses round 5's Yahoo Nifty file (`data/india/nifty.json`) and round 5's Nifty futures data, and downloads nothing. **Round 196** uses round 5's Yahoo Nifty file (`data/india/nifty.json`) and round 5's Nifty futures data, and downloads nothing. **Round 197** uses round 10's futures and round 134's share returns, and downloads nothing. **Round 198** uses round 185's cache of NSE's daily share files, and downloads nothing. **Round 199** uses round 185's cache of NSE's daily share files and round 5's Nifty data, and downloads nothing. **Round 200** uses round 8's NSE share files already in `data/` and downloads nothing. **Round 201** uses round 10's daily futures files and round 134's share returns, and downloads nothing. **Round 202** uses round 8's NSE share files already in `data/` and downloads nothing. **Round 203** uses round 185's cache of NSE's daily share files and round 5's Nifty data, and downloads nothing. **Round 204** uses round 183's NSDL pages in `data/fpi183/` and round 5's Nifty data, and downloads nothing. **Round 205** uses round 183's NSDL pages in `data/fpi183/` and round 5's Nifty data, and downloads nothing. **Round 206** reads NSE's daily share files already in `data/nsecm/cm/` (the listing counts cached as `data/india/listings206.json`, kept out of the repo) and round 5's Nifty data, and downloads nothing. **Round 207** uses round 183's NSDL pages in `data/fpi183/` (their rupee reference rates) and round 5's Nifty data, and downloads nothing. **Round 208** rereads the F&O day files already in `data/nsefo/` (May 2016 on) for the Nifty's at-the-money option volatility and each stock future's open interest value, keeps them in `data/nsefo/icorr208.pkl`, uses round 107's stock volatilities and round 77's Nifty future, and downloads nothing. **Round 209** uses round 208's cache, round 107's stock volatilities and round 77's Nifty future, and downloads nothing. **Round 210** queries GDELT's Global Knowledge Graph in Google BigQuery (data: the GDELT Project) for articles naming round 97's companies whose web addresses read as raising new equity (`scripts/round3/gdeltbq.py raises` holds the query; about 180 GB scanned for April 2016 to 2020 and 142 GB for 2021 to November 2026, the second pull made only after the rule was frozen), keeps them in `data/gdelt210/`, and reads round 10's cache. **Round 211** reads round 144's GDELT results news for 2016 to 2020 and round 5's Nifty data; for the test years it ran round 144's query summed over all companies for each of the 71 month-ends from January 2021 to November 2026 in Google BigQuery (`scripts/round3/gdeltbq.py results_market` holds the query; about 216 GB scanned, after the rule was frozen; data: the GDELT Project), kept in `data/gdelt211/`. **Round 212** downloads the EEM ETF's daily closes from Yahoo's chart service into `data/eem212/` (kept out of the repo; md5 and address in `results/round212/source.json`), and uses round 5's Nifty and round 6's dollar-rupee files. **Round 213** uses round 212's EEM file, round 5's Nifty and round 6's dollar-rupee files, and downloads nothing. **Round 214** downloads the daily closes of ^TNX and ^IRX from Yahoo's chart service into `data/curve214/` (kept out of the repo; md5s and address in `results/round214/source.json`), and uses round 5's Nifty data. **Round 215** downloads the daily closes of COMEX copper and gold futures (HG=F, GC=F) from Yahoo's chart service into `data/metal215/` (kept out of the repo; md5s and address in `results/round215/source.json`), and uses round 5's Nifty data and round 214's code. **Round 216** downloads the daily dividend-adjusted closes of the HYG and IEF ETFs from Yahoo's chart service into `data/credit216/` (kept out of the repo; md5s and address in `results/round216/source.json`), and uses round 5's Nifty data and round 215's code. **Round 217** queries GDELT's Global Knowledge Graph in Google BigQuery (data: the GDELT Project) for articles naming round 97's companies whose web addresses read as an officer, director or auditor resigning, April 2016 to 2020 (`scripts/round3/gdeltbq.py exits` holds the query; about 180 GB scanned), keeps them in `data/gdelt217/`, and reads round 10's cache. **Round 218** queries GDELT's Global Knowledge Graph in Google BigQuery (data: the GDELT Project) for articles naming round 97's companies whose web addresses read as capacity expansion, April 2016 to 2020, summed in BigQuery into one row per fit expiry of the companies flagged in the 60 days before and the age of each one's latest article (`scripts/round3/gdeltbq.py capex_flags` holds the query; about 180 GB scanned), keeps them in `data/gdelt218/`, and reads round 10's cache. **Round 219** uses round 7's Nifty option files in `data/nseopt/` and round 5's Nifty data, and downloads nothing. **Round 220** uses round 7's Nifty option files in `data/nseopt/` and round 5's Nifty data, and downloads nothing. **Round 221** uses round 7's Nifty option files in `data/nseopt/` and round 5's Nifty data, and downloads nothing. **Round 222** uses round 10's futures and round 134's share returns, and downloads nothing. **Round 223** uses round 7's Nifty option files in `data/nseopt/` and round 5's Nifty data, and downloads nothing. **Round 224** reads the Bank Nifty options in round 7's files in `data/nseopt/` and round 5's Yahoo Bank Nifty file, and downloads nothing. **Round 225** reads round 144's GDELT results news in `data/gdelt144/` and round 10's caches, and downloads nothing. **Round 226** reuses rounds 7 and 224's option files and round 5's index closes, and downloads nothing. **Round 227** downloads NSDL's fortnightly sector-wise FPI pages from `www.fpi.nsdl.co.in` into `data/nsdl227/` (2012 to 2020 only) and reuses round 6's sector indices. **Round 228** reuses round 227's NSDL pages and round 6's sector indices, and downloads nothing. **Round 229** reuses the data of rounds 212, 219 and 224, and downloads nothing. **Round 230** reads round 183's NSDL pages in `data/fpi183/` for the debt lines, and downloads nothing. **Round 231** reads round 96's Wikipedia page views in `data/wiki/`, and downloads nothing. **Round 232** uses only round 5's Nifty, and downloads nothing. **Round 233** pulled no data: it stopped at BigQuery's dry run. **Round 234** reuses round 215's copper closes and round 6's Nifty Metal index, and downloads nothing. **Round 235** reuses round 183's NSDL pages and round 6's Nifty Next 50 index, and downloads nothing. **Round 236** reuses round 5's India VIX and round 6's Nifty Midcap 50 index, and downloads nothing. **Round 237** downloads Yahoo's daily Nasdaq Composite closes (`^IXIC`) into `data/nasdaq237/` and reuses round 6's Nifty IT index. **Round 238** reuses round 6's dollar-rupee closes and Nifty Pharma index, and downloads nothing. **Round 239** downloads Yahoo's daily Brent closes (`BZ=F`) into `data/oil239/` and reuses round 6's Nifty Auto index. **Round 240** reuses round 5's India VIX and round 6's Nifty FMCG index, and downloads nothing. **Round 241** reads GDELT's dividend-increase flags for the fit years from BigQuery into `data/gdelt241/` (about $1.05). **Round 242** reads GDELT's dividend-increase flags with a 365-day window for the fit years from BigQuery into `data/gdelt242/` (about $1.21). **Round 243** reads GDELT's acquisition flags with a 365-day window for the fit years from BigQuery into `data/gdelt243/` (about $1.21). **Round 244** reads GDELT's demerger flags with a 365-day window for the fit years from BigQuery into `data/gdelt244/` (about $1.21). **Round 245** reads GDELT's default and insolvency flags with a 365-day window for the fit years from BigQuery into `data/gdelt245/` (about $1.21). **Round 246** reads GDELT's stock split and bonus issue flags with a 365-day window for the fit years from BigQuery into `data/gdelt246/` (about $1.21). **Round 247** reuses round 105's cache of index options and round 34's saved list of RBI announcement days, and downloads nothing. **Round 248** reuses round 12's option book, round 10's context and round 225's GDELT results days, and downloads nothing. **Round 249** downloads the Fed's 25 meeting pages again from `www.federalreserve.gov` into `data/fomc/` (kept out of the repo; md5s in `results/round249/source_md5.json`) and reuses round 105's cache of index options. **Round 250** reads each EQ share's open, high, low, close, previous close, rupees traded and trades from NSE's share files already in `data/nsecm/cm/` (kept as `data/india/ohlc250.npz` by `scripts/round3/ohlc250.py`, out of the repo) and round 8's split events; its checks reread the F&O files from 2021 for the nearest stock future's open and close (`data/india/fut250.pkl`). It downloads nothing. **Round 251** rereads the F&O files from May 2016 for every stock future's daily close and contracts traded (`data/india/fut251.pkl`) and uses round 250's table; **rounds 252 and 253** use the same files. **Round 254** uses round 250's share panel. **Rounds 255 and 256** use round 5's Yahoo files of the Nifty and Bank Nifty; **rounds 257, 259 and 260** use round 250's share panel and round 252's futures returns; **round 258** rereads the share files from 2013 for each line's ISIN (`data/india/listings258.json`). None downloads anything.

**Why not LOBSTER.** LOBSTER's free sample files are no longer offered, and its academic trial terms forbid publishing results derived from the data, which a repo with figures would do. ITCH covers the same ground at the message level.

---

## Notebooks

All three are executed in place by `make notebooks`, so the committed outputs are real. 01 and 02 use the AAPL ITCH stream when present and the simulated market otherwise, and say which at the top; 03 needs both real days.

- [`01_order_flow.ipynb`](notebooks/01_order_flow.ipynb): replay audit, the 6-d Hawkes fit and its time-rescaling test, window-by-window stability through the day, and two failure modes on controlled simulations: forcing one decay rate onto flow with two time scales (fixed by a full decay matrix), and coarse timestamps (estimates hold to 1 ms but collapse at 10 ms for a 5 ms kernel).
- [`02_quoting_and_execution.ipynb`](notebooks/02_quoting_and_execution.ipynb): A/k and volatility calibration, exact vs closed-form GLFT, the three-policy backtest with attribution, and the stress tests: latency from 0 to 50 ms, markouts, sensitivity to the uncalibrated risk aversion, Almgren-Chriss replayed from many start times, and a variance-ratio check of how far the price departs from a random walk.
- [`03_real_microstructure.ipynb`](notebooks/03_real_microstructure.ipynb): OFI in and out of sample, the micro-price on event and clock horizons, Kaplan-Meier against Aalen-Johansen, why the queue-reactive model falls short, the forecasting results, and what each of these does not show.

---

## Limitations

- **No feedback from our orders.** Virtual orders never change the replayed flow: fills, queue position and impact are computed against a market that does not know we exist. This is standard for L3 replay and is optimistic for large sizes or aggressive quoting.
- **Two days, four stocks, one venue.** Every real-data result is from 30 Jul and 30 Aug 2019 on Nasdaq's own book: no consolidated NBBO, other exchanges or dark pools. Differences of a few percent between models are within what another pair of days could reverse.
- **Hidden liquidity.** Non-displayed orders and midpoint executions appear in ITCH only as trades; they are counted in the audit but not modelled in queue position.
- **Executions away from the queue front.** Up to 0.74% of visible executions per symbol-day hit an order that was not first in its queue. The cause is not identified; the backtests are unaffected because a virtual order only fills after the shares ahead of it trade.
- **Every market-making policy loses.** The 100 ms quoting backtest has no queue-position management, a single fixed latency and flat fees. The queue-aware maker adds those, plus real 2019 fees, and still only breaks even with the top rebate tier on five test days; see [Can it make money?](#can-it-make-money-a-pre-registered-strategy-test).
- **Round 2's two positive totals are not edges.** Each rests on one of 13 test days; see [Round 2](#round-2-more-days-more-ideas-the-same-test).
- **Round 3's daily results are for portfolios, not trades.** Industry portfolios are not directly tradable and every cost there is an assumption; see [Round 3](#round-3-daily-data-since-1926-6700-unseen-days).
- **The queue-reactive model does not reproduce price dynamics** for these stocks; it is included as a calibrated negative result, not a simulator to rely on.
- **The micro-price helps only on event time.** On a 1 s clock it is worse than the mid for the large-tick names, and a quoting policy lives on a clock.
- **Execution.** The Almgren-Chriss replay has temporary impact only, since the book refills between slices; the transient-impact study prices schedules with a fitted propagator rather than replaying them.
- **Uncalibrated preferences.** Risk aversion ($\gamma$, $\lambda$) is a choice, and notebook 02 shows how much results move with it.
- **Simulated results are a test bed.** The generator has no informed flow, so its market-making P&L is not evidence that any policy works on a real venue.

---

## Layout

```
cpp/include/tickforge/   types, flat_id_map, order_book, matching_engine, itch, event_io, replay,
                         features, hawkes, hawkes_sumexp, queue_reactive, synthetic, quoting,
                         backtest, execution
cpp/src/                 implementations
cpp/tools/               tf_extract (ITCH -> .tfev per symbol), tf_replay (audit as JSON)
cpp/tests/               GoogleTest suites
cpp/bench/               bench_core (Google Benchmark), latency (per-message percentiles)
bindings/module.cpp      pybind11 module tickforge._core
python/tickforge/        typed Python API (py.typed, _core.pyi stubs): core, data, flow, hawkes,
                         microstructure, survival, queue_reactive, quoting, execution, analysis,
                         forecast
tests/                   pytest
scripts/                 real_studies.py, forecast_benchmark.py, report_tables.py, make_figures.py,
                         run_benchmarks.py, run_notebooks.py
notebooks/               executed notebooks
results/, docs/figures/  generated outputs
```

Build requirements: CMake ≥ 3.24, a C++20 compiler, zlib, GoogleTest and Google Benchmark (system packages, or fetched by CMake if absent), Python ≥ 3.10 with NumPy and SciPy. `pip install ".[dev]"` builds the extension with scikit-build-core; `pip install ".[research]"` adds scikit-learn for the forecasting benchmark, and the deep model needs PyTorch.

## References

**Order flow and price formation**

- Bacry, E., Mastromatteo, I. and Muzy, J.-F. (2015). Hawkes processes in finance. *Market Microstructure and Liquidity*.
- Bouchaud, J.-P., Gefen, Y., Potters, M. and Wyart, M. (2004). Fluctuations and response in financial markets: the subtle nature of 'random' price changes. *Quantitative Finance*.
- Cont, R., Cucuringu, M. and Zhang, C. (2023). Cross-impact of order flow imbalance in equity markets. *Quantitative Finance*.
- Cont, R., Kukanov, A. and Stoikov, S. (2014). The price impact of order book events. *Journal of Financial Econometrics*.
- Eisler, Z., Bouchaud, J.-P. and Kockelkoren, J. (2012). The price impact of order book events: market orders, limit orders and cancellations. *Quantitative Finance*.
- Hardiman, S. J., Bercot, N. and Bouchaud, J.-P. (2013). Critical reflexivity in financial markets: a Hawkes process analysis. *The European Physical Journal B*.
- Hawkes, A. G. (1971). Spectra of some self-exciting and mutually exciting point processes. *Biometrika*.
- Lillo, F. and Farmer, J. D. (2004). The long memory of the efficient market. *Studies in Nonlinear Dynamics & Econometrics*.
- Ogata, Y. (1981). On Lewis' simulation method for point processes. *IEEE Transactions on Information Theory*.
- Ozaki, T. (1979). Maximum likelihood estimation of Hawkes' self-exciting point processes. *Annals of the Institute of Statistical Mathematics*.
- Stoikov, S. (2018). The micro-price: a high-frequency estimator of future prices. *Quantitative Finance*.
- Xu, K., Gould, M. D. and Howison, S. D. (2019). Multi-level order-flow imbalance in a limit order book. arXiv:1907.06230.

**Queues and fills**

- Aalen, O. O. and Johansen, S. (1978). An empirical transition matrix for non-homogeneous Markov chains based on censored observations. *Scandinavian Journal of Statistics*.
- Bodor, H. and Carlier, L. (2024). A novel approach to queue-reactive models: the importance of order sizes. arXiv:2405.18594.
- Huang, W., Lehalle, C.-A. and Rosenbaum, M. (2015). Simulating and analyzing order book data: the queue-reactive model. *Journal of the American Statistical Association*.
- Kaplan, E. L. and Meier, P. (1958). Nonparametric estimation from incomplete observations. *Journal of the American Statistical Association*.
- Lehalle, C.-A. and Mounjid, O. (2017). Limit order strategic placement with adverse selection risk and the role of latency. *Market Microstructure and Liquidity*. arXiv:1610.00261.
- Lo, A. W., MacKinlay, A. C. and Zhang, J. (2002). Econometric models of limit-order executions. *Journal of Financial Economics*.

- Miller, E. M. (1977). Risk, uncertainty, and divergence of opinion. *Journal of Finance* 32(4), 1151-1168.
- Moallemi, C. C. and Yuan, K. (2016). A model for queue position valuation in a limit order book. Working paper, Columbia Business School.

**Volatility**

- Barndorff-Nielsen, O. E., Hansen, P. R., Lunde, A. and Shephard, N. (2008). Designing realized kernels to measure the ex post variation of equity prices in the presence of noise. *Econometrica*.
- Yuan, K., Zheng, L. and Zhu, Q. (2006). Are investors moonstruck? Lunar phases and stock returns. *Journal of Empirical Finance* 13(1), 1-23.
- Zhang, L., Mykland, P. A. and Aït-Sahalia, Y. (2005). A tale of two time scales. *Journal of the American Statistical Association*.

**Market making and execution**

- Alfonsi, A., Schied, A. and Slynko, A. (2012). Order book resilience, price manipulation, and the positive portfolio problem. *SIAM Journal on Financial Mathematics*.
- Almgren, R. and Chriss, N. (2001). Optimal execution of portfolio transactions. *Journal of Risk*.
- Asness, C. S., Moskowitz, T. J. and Pedersen, L. H. (2013). Value and momentum everywhere. *Journal of Finance* 68(3), 929-985.
- Avellaneda, M. and Stoikov, S. (2008). High-frequency trading in a limit order book. *Quantitative Finance*.
- Barroso, P. and Santa-Clara, P. (2015). Momentum has its moments. *Journal of Financial Economics* 116(1), 111-120.
- Barzykin, A., Bergault, P., Guéant, O. and Lemmel, M. (2025). Optimal quoting under adverse selection and price reading. arXiv:2508.20225.
- Blitz, D., Huij, J. and Martens, M. (2011). Residual momentum. *Journal of Empirical Finance* 18(3), 506-521.
- Cederburg, S., O'Doherty, M. S., Wang, F. and Yan, X. (2020). On the performance of volatility-managed portfolios. *Journal of Financial Economics* 138(1), 95-117.
- Chan, K., Hameed, A. and Tong, W. (2000). Profitability of momentum strategies in the international equity markets. *Journal of Financial and Quantitative Analysis* 35(2), 153-172.
- Cooper, M. J., Gutierrez, R. C. and Hameed, A. (2004). Market states and momentum. *Journal of Finance* 59(3), 1345-1365.
- Daniel, K. and Moskowitz, T. J. (2016). Momentum crashes. *Journal of Financial Economics* 122(2), 221-247.
- Ehsani, S. and Linnainmaa, J. T. (2022). Factor momentum and the momentum factor. *Journal of Finance* 77(3), 1877-1919.
- Gao, L., Han, Y., Li, S. Z. and Zhou, G. (2018). Market intraday momentum. *Journal of Financial Economics* 129(2), 394-414.
- Gatheral, J. (2010). No-dynamic-arbitrage and market impact. *Quantitative Finance*.
- Guéant, O., Lehalle, C.-A. and Fernandez-Tapia, J. (2013). Dealing with the inventory risk: a solution to the market making problem. *Mathematics and Financial Economics*.
- Gupta, T. and Kelly, B. (2019). Factor momentum everywhere. *Journal of Portfolio Management* 45(3), 13-36.
- Moreira, A. and Muir, T. (2017). Volatility-managed portfolios. *Journal of Finance* 72(4), 1611-1644.
- Moskowitz, T. J. and Grinblatt, M. (1999). Do industries explain momentum? *Journal of Finance* 54(4), 1249-1290.
- Moskowitz, T. J., Ooi, Y. H. and Pedersen, L. H. (2012). Time series momentum. *Journal of Financial Economics* 104(2), 228-250.
- Novy-Marx, R. and Velikov, M. (2016). A taxonomy of anomalies and their trading costs. *Review of Financial Studies* 29(1), 104-147.
- Obizhaeva, A. A. and Wang, J. (2013). Optimal trading strategy and supply/demand dynamics. *Journal of Financial Markets*.
- Rapach, D. E., Strauss, J. K. and Zhou, G. (2013). International stock return predictability: what is the role of the United States? *Journal of Finance* 68(4), 1633-1662.

**Calendar rules, sectors, options and Indian markets (rounds 5 to 95)**

- Aboody, D., Even-Tov, O., Lehavy, R. and Trueman, B. (2018). Overnight returns and firm-specific investor sentiment. *Journal of Financial and Quantitative Analysis* 53(2), 485-505.
- Amihud, Y. (2002). Illiquidity and stock returns: cross-section and time-series effects. *Journal of Financial Markets* 5(1), 31-56.
- Ang, A., Hodrick, R. J., Xing, Y. and Zhang, X. (2006). The cross-section of volatility and expected returns. *Journal of Finance* 61(1), 259-299.
- Antonacci, G. (2014). *Dual Momentum Investing: An Innovative Strategy for Higher Returns with Lower Risk*. McGraw-Hill.
- Ariel, R. A. (1987). A monthly effect in stock returns. *Journal of Financial Economics* 18(1), 161-174.
- Ariel, R. A. (1990). High stock returns before holidays: existence and evidence on possible causes. *Journal of Finance* 45(5), 1611-1626.
- Asness, C. S., Moskowitz, T. J. and Pedersen, L. H. (2013). Value and momentum everywhere. *Journal of Finance* 68(3), 929-985.
- Avellaneda, M. and Lipkin, M. D. (2003). A market-induced mechanism for stock pinning. *Quantitative Finance* 3(6), 417-425.
- Baker, M., Bradley, B. and Wurgler, J. (2011). Benchmarks as limits to arbitrage: understanding the low-volatility anomaly. *Financial Analysts Journal* 67(1), 40-54.
- Bakshi, G. and Kapadia, N. (2003). Delta-hedged gains and the negative market volatility risk premium. *Review of Financial Studies* 16(2), 527-566.
- Bali, T. G., Cakici, N. and Whitelaw, R. F. (2011). Maxing out: stocks as lotteries and the cross-section of expected returns. *Journal of Financial Economics* 99(2), 427-446.
- Banz, R. W. (1981). The relationship between return and market value of common stocks. *Journal of Financial Economics* 9(1), 3-18.
- Bekaert, G. and Hoerova, M. (2014). The VIX, the variance premium and stock market volatility. *Journal of Econometrics* 183(2), 181-192.
- Blitz, D., Hanauer, M. X. and Vidojevic, M. (2020). The idiosyncratic momentum anomaly. *International Review of Economics and Finance* 69, 932-957.
- Blitz, D., Huij, J. and Martens, M. (2011). Residual momentum. *Journal of Empirical Finance* 18(3), 506-521.
- Blitz, D., Huij, J., Lansdorp, S. and Verbeek, M. (2013). Short-term residual reversal. *Journal of Financial Markets* 16(3), 477-504.
- Bose, S. and Coondoo, D. (2004). The impact of FII regulations in India: a time-series intervention analysis of equity flows. *Money and Finance* (ICRA Bulletin).
- Bouman, S. and Jacobsen, B. (2002). The Halloween indicator, "sell in May and go away": another puzzle. *American Economic Review* 92(5), 1618-1635.
- Brock, W., Lakonishok, J. and LeBaron, B. (1992). Simple technical trading rules and the stochastic properties of stock returns. *Journal of Finance* 47(5), 1731-1764.
- Carr, P. and Wu, L. (2009). Variance risk premiums. *Review of Financial Studies* 22(3), 1311-1341.
- Chakrabarti, R. (2001). FII flows to India: nature and causes. *Money and Finance* (ICRA Bulletin) 2(7).
- Chen, H., Chen, S., Chen, Z. and Li, F. (2019). Empirical investigation of an equity pairs trading strategy. *Management Science* 65(1), 370-389.
- Chen, H., Noronha, G. and Singal, V. (2004). The price response to S&P 500 index additions and deletions: evidence of asymmetry and a new explanation. *Journal of Finance* 59(4), 1901-1930.
- Cliff, M., Cooper, M. J. and Gulen, H. (2008). Return differences between trading and non-trading hours: like night and day. Working paper.
- Cremers, M. and Weinbaum, D. (2010). Deviations from put-call parity and stock return predictability. *Journal of Financial and Quantitative Analysis* 45(2), 335-367.
- Cross, F. (1973). The behavior of stock prices on Fridays and Mondays. *Financial Analysts Journal* 29(6), 67-69.
- Da, Z., Gurun, U. G. and Warachka, M. (2014). Frog in the pan: continuous information and momentum. *Review of Financial Studies* 27(7), 2171-2218.
- De Bondt, W. F. M. and Thaler, R. (1985). Does the stock market overreact? *Journal of Finance* 40(3), 793-805.
- Dichev, I. D. and Janes, T. D. (2003). Lunar cycle effects in stock returns. *Journal of Private Equity* 6(4), 8-29.
- Do, B. and Faff, R. (2010). Does simple pairs trading still work? *Financial Analysts Journal* 66(4), 83-95.
- Driessen, J., Maenhout, P. J. and Vilkov, G. (2009). The price of correlation risk: evidence from equity options. *Journal of Finance* 64(3), 1377-1406.
- Ehsani, S. and Linnainmaa, J. T. (2022). Factor momentum and the momentum factor. *Journal of Finance* 77(3), 1877-1919.
- Fama, E. F. and French, K. R. (1996). Multifactor explanations of asset pricing anomalies. *Journal of Finance* 51(1), 55-84.
- Fama, E. F. and MacBeth, J. D. (1973). Risk, return, and equilibrium: empirical tests. *Journal of Political Economy* 81(3), 607-636.
- Frazzini, A. and Pedersen, L. H. (2014). Betting against beta. *Journal of Financial Economics* 111(1), 1-25.
- Gatev, E., Goetzmann, W. N. and Rouwenhorst, K. G. (2006). Pairs trading: performance of a relative-value arbitrage rule. *Review of Financial Studies* 19(3), 797-827.
- George, T. J. and Hwang, C.-Y. (2004). The 52-week high and momentum investing. *Journal of Finance* 59(5), 2145-2176.
- Gervais, S., Kaniel, R. and Mingelgrin, D. H. (2001). The high-volume return premium. *Journal of Finance* 56(3), 877-919.
- Goyal, A. and Saretto, A. (2009). Cross-section of option returns and volatility. *Journal of Financial Economics* 94(2), 310-326.
- Gupta, T. and Kelly, B. (2019). Factor momentum everywhere. *Journal of Portfolio Management* 45(3), 13-36.
- Gutierrez, R. C. and Prinsky, C. A. (2007). Momentum, reversal, and the trading behaviors of institutions. *Journal of Financial Markets* 10(1), 48-75.
- Hartzmark, S. M. and Solomon, D. H. (2013). The dividend month premium. *Journal of Financial Economics* 109(3), 640-660.
- Heston, S. L. and Sadka, R. (2008). Seasonality in the cross-section of stock returns. *Journal of Financial Economics* 87(2), 418-445.
- Ikenberry, D. L., Rankine, G. and Stice, E. K. (1996). What do stock splits really signal? *Journal of Financial and Quantitative Analysis* 31(3), 357-375.
- Jegadeesh, N. (1990). Evidence of predictable behavior of security returns. *Journal of Finance* 45(3), 881-898.
- Jegadeesh, N. and Titman, S. (1993). Returns to buying winners and selling losers: implications for stock market efficiency. *Journal of Finance* 48(1), 65-91.
- Kaniel, R., Saar, G. and Titman, S. (2008). Individual investor trading and stock returns. *Journal of Finance* 63(1), 273-310.
- Keloharju, M., Linnainmaa, J. T. and Nyberg, P. (2016). Return seasonalities. *Journal of Finance* 71(4), 1557-1590.
- Kumar, A. (2009). Who gambles in the stock market? *Journal of Finance* 64(4), 1889-1933.
- Kumari, D. and Mahendra, R. (2006). Day-of-the-week and other market anomalies in the Indian stock market. *International Journal of Emerging Markets* 1(3).
- Lakonishok, J. and Smidt, S. (1988). Are seasonal anomalies real? A ninety-year perspective. *Review of Financial Studies* 1(4), 403-425.
- Lehmann, B. N. (1990). Fads, martingales, and market efficiency. *Quarterly Journal of Economics* 105(1), 1-28.
- Lewellen, J. (2015). The cross-section of expected stock returns. *Critical Finance Review* 4(1), 1-44.
- Lucca, D. O. and Moench, E. (2015). The pre-FOMC announcement drift. *Journal of Finance* 70(1), 329-371.
- Moskowitz, T. J., Ooi, Y. H. and Pedersen, L. H. (2012). Time series momentum. *Journal of Financial Economics* 104(2), 228-250.
- Ni, S. X., Pearson, N. D. and Poteshman, A. M. (2005). Stock price clustering on option expiration dates. *Journal of Financial Economics* 78(1), 49-87.
- Sehgal, S. and Balakrishnan, I. (2002). Contrarian and momentum strategies in the Indian capital market. *Vikalpa* 27(1), 13-19.
- Shleifer, A. (1986). Do demand curves for stocks slope down? *Journal of Finance* 41(3), 579-590.
- Shumway, T. (1997). The delisting bias in CRSP data. *Journal of Finance* 52(1), 327-340.
- Stoll, H. R. and Whaley, R. E. (1987). Program trading and expiration-day effects. *Financial Analysts Journal* 43(2), 16-28.
- Vasquez, A. (2017). Equity volatility term structures and the cross-section of option returns. *Journal of Financial and Quantitative Analysis* 52(6), 2727-2754.
- Vipul (2005). Futures and options expiration-day effects: the Indian evidence. *Journal of Futures Markets* 25(11), 1045-1065.
- Xing, Y., Zhang, X. and Zhao, R. (2010). What does the individual option volatility smirk tell us about future equity returns? *Journal of Financial and Quantitative Analysis* 45(3), 641-662.

**Forecasting**

- Prata, M., Masi, G., Berti, L., Arrigoni, V., Coletta, A., Cannistraci, I., Vyetrenko, S., Velardi, P. and Bartolini, N. (2023). LOB-based deep learning models for stock price trend prediction: a benchmark study. arXiv:2308.01915.
- Wang, H. (2025). Exploring microstructural dynamics in cryptocurrency limit order books: better inputs matter more than stacking another hidden layer. arXiv:2506.05764.
- Zhang, Z., Zohren, S. and Roberts, S. (2019). DeepLOB: deep convolutional neural networks for limit order books. *IEEE Transactions on Signal Processing*.

**Data**

- Nasdaq TotalView-ITCH 5.0 specification.

## License

MIT
