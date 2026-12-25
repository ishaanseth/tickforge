# tickforge: where things stand (24 December 2026)

**Round 250 passed the bar as written, but is not yet to be trusted.** It held the shares that retail buyers favour
short during the session (sold at the next open, bought back at the close), with the rest of the book long, picked by
a model retrained each January on earlier years only. On January 2021 to November 2026 it made 53% a year after costs
(Newey-West t 8.0, all 6 years up). Checks after the test found that the gain comes almost entirely from selling
shares that have no futures at NSE's printed opening-auction price; on shares that do have futures, the futures' own
open to close shows nothing, and at twice the costs the book makes 4.6% a year. It needs a paper record with real
fills before it is worth money. The search changed approach from round 250 ([`NEW_SEARCH.md`](NEW_SEARCH.md)).

Before round 250, no strategy had passed. 275 rounds have tried 380 ideas or tests; rounds 251 to 253 (stock futures
held for a week or a month, picked by the same kind of model) did not qualify on their fit years, and round 254
(switching between ETFs on the same index) failed its data check. Rounds 255 to 260 tested eleven setups that Indian
trading influencers teach (breakouts, CPR, NR7, Supertrend, moving averages, MACD, RSI(2), Bollinger Bands, open equals
high or low, strong IPO listings); only NR7 on the Nifty qualified on its fit years, and it lost money on its test.
Round 261 tried four intraday setups on minute bars of the Nifty and Bank Nifty futures (opening range breakout, VWAP,
gap fade, first-half-hour momentum): the opening range breakout on Bank Nifty made 15.8% a year before costs on
2011 to 2020, but every setup lost money after costs. Round 262 tested the 9:20 short straddle on option minute
bars from 2021 to 2026: on Nifty expiry days, with a 50% stop on each leg, it earned on January 2024 to June 2026 data
it never saw (p 0.003, every year up), the closest any India rule has come, but short of the bar; most of the gain
came in 2024. Round 271 bought new listings five days after their anchor investors' lock-in
ended: it made 38% a year on 2021 to November 2026 (t 3.75, every year up) but missed the bar (p 0.000182), and much
of its return is the market's. Round 274, the first to use NSE's share-lending files, lost money on its fit years. An audit of round 250 found no look-ahead, but its
gain depends on extreme opening-auction prints that real orders mostly could not get: on shares with futures it earns
nothing, and it faded after NSE changed its pre-open session on 7 September 2026. Under the point-in-time rules in
[`METHOD.md`](METHOD.md), which every round from 63 follows, a rule must earn a positive mean on January 2021 to
November 2026 that it never saw, at a one-sided p below 0.05 divided by every test so far (now **0.000132**, set by 380 tests), by
Newey-West and by a 6-month block bootstrap, and stay positive at 1.5 times the costs.

The README has a section for every round; every table in it is written by a script from the JSON files in
`results/`. This page is the short version.

**Crypto is searched separately** ([`crypto/METHOD.md`](crypto/METHOD.md)), with its own rounds (C1, C2, ...), its own
count of ideas and its own bar. Rounds C1 to C22 tested 37 ideas on daily Bitcoin and Ether closes (trend filters,
weekends, buying after a big fall, the turn of the month, the halving cycle, RSI 2, volatility management, a
Bitcoin-Ether rotation, Fed announcement days, Wikipedia attention spikes, momentum and low volatility across Binance coins, new Binance listings, short-term reversal, volume shocks, altcoin season, funding carry on perpetuals, shorting new perpetuals, buying after leverage flushes, futures basis held to expiry, funding gaps between margin pools, on-chain token value); none passed. The closest, holding Bitcoin
while it closes above its 50-day average, made 33% a year after costs on 2021 to November 2026 against 29% for simply
holding it, at p 0.046 against a crypto bar of 0.0125. After India's 30% tax on gains and 1% TDS on each sale it kept
9% to 21% a year.

## What the repo contains

- **A C++20 limit-order-book engine** that replays Nasdaq TotalView-ITCH 5.0 with invariant audits (8.35 million
  messages, zero violations), with typed Python bindings, and microstructure studies on real Nasdaq days.
- **A strategy search in 249 rounds**, each run the same way: plan committed first, then code and tests, then a data
  check, then a fit on early years, then a frozen rule, then one test on later years.
- **Indian market data machinery**: Nifty and Bank Nifty futures with today's Indian charges, NSE's daily share,
  delivery and F&O files, a monthly long-short stock-futures book (round 10's machine), NSDL's daily foreign-investor
  flows, and company news from GDELT and attention from Wikipedia through Google BigQuery.
- **Paper records** for rounds 9, 62, 66 and 250 in [`paper/`](../paper/), run each weekday evening from January 2027 with
  no money in, and a [dashboard](https://ishaanseth.github.io/tickforge/) of the rounds.

## The closest results

| Round | Rule | Out-of-sample result | Bar then | Why it is not a pass |
|---|---|---|---|---|
| 9 | Nifty weekly hedged straddle (round 7's frozen rule) | 3.4% a year, p 0.0033, up all 8 years | 0.00088 | Above the bar; the edge is about the size of the costs |
| 62 | Four weak Indian edges held together | 5.9% a year, p 0.0003 as run | 0.0004 | Two parts traded at the close their signal was read from; at the next close p is 0.00055 against 0.000397 |
| 119 | Selling Bank Nifty strangles 2% out in the last three days | 6.4% a year, p 0.0023, up all 6 years | 0.000243 | Above the bar |
| 66 | Stock futures near their 52-week high, fitted on 2010 to 2020 | 12.7% a year, p 0.061 | 0.000379 | Far above the bar |
| 136 | Call against put open-interest growth in stock futures | 5.5% a year, p 0.062 | 0.000221 | Far above the bar |

Under rule 3 of `METHOD.md`, a new idea that builds on any of these test results can only go to a paper record, not
to a new test.

## The rounds in groups

| Rounds | What was tried | Outcome |
|---|---|---|
| 1 to 4 | Nasdaq microstructure, US daily data since 1926, Europe, Japan and Asia Pacific | Near misses in the US and Europe that faded after 2000 |
| 5 to 9 | Nifty calendar rules, sectors, option selling, stock picking | Option selling came closest (rounds 7 and 9) |
| 10 to 62 | Signals from NSE stock futures and options, 2016 to 2020 fits | Several fit-year winners lost money on 2021 to 2026; round 62 passed only as first run |
| 63 to 92 | The same family on eleven years of futures, index positioning, option-implied signals | Round 66 the closest; no pass |
| 93 to 145 | Foreign flows, news from GDELT, Wikipedia attention, index option selling | Round 119's strangles and round 136's open interest held up but missed the bar |
| 146 to 199 | Share-file signals, locked limit closes, foreign investors' daily flows, market-wide timing | Nothing qualified that then passed |
| 200 to 249 | Quarter-turn reversals, implied correlation, equity raising, results-news tone, India against emerging markets, US macro signs, company news (officer exits, new plants, dividend increases, acquisitions, demergers, defaults, splits), skew and calendar trades in Nifty and Bank Nifty options, straddles sold across RBI and Fed policy days and outside results months, the results-month premium in shares and in the Nifty, foreign investors' sector and bond flows, Wikipedia views before market moves, metal shares after copper, IT shares after the Nasdaq, pharma after the rupee, autos after oil, midcaps and FMCG after fear, three near misses held together | Three qualified (210, 211, 229) and failed their tests |

### Rounds 1 to 30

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


## Lessons

- **Fits that lean against the market do not last.** Seven rules qualified on their fit years with a clearly negative
  beta (rounds 143, 156, 166, 181, 194, 210 and 211) and all seven failed their tests. Round 197 showed that round
  192's fit came mostly from such a lean.
- **The edges that survived out of sample sell option premium.** Rounds 9 and 119 sold index options and made money
  in every test year (round 7, their monthly cousin, also made money), but none reached the bar, and round 9's
  edge was about the size of its costs.
- **The bar keeps rising.** Every idea counts, so each new test needs a smaller p; at 339 tests a rule needs a t of
  about 3.6 on six years.
- **The data that most untested ideas need is out of reach.** NSE and BSE refuse automated downloads, so company
  results dates, accounts and ownership are not available; the search does not get around that. Pre-May 2016 F&O
  files were lost from the search's machine, so stock-futures fits run from July 2016. NSE's archive served sample files
  from 2012 and 2015 again on 24 December 2026, so a longer fit may be possible for a new idea.

## Costs

Google BigQuery has cost $66.83 of the $200 cap set for this project, all of it public datasets (Wikipedia page views
and GDELT news). Every query is dry-run first and logged.
