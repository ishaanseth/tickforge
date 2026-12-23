# How to find new ideas (from India round 267 and crypto round C12)

By 23 December 2026 the India search had tried 370 ideas in 266 rounds and the crypto search 26 ideas in 11 rounds,
and none had passed. The searcher reported that the ideas it could still reach were variants of ones already tested.
This page sets out how quant researchers generate new ideas, what each method gives on the data this repo can reach,
and a ranked list of candidates that are not repeats of earlier rounds. It changes none of the rules in
[`METHOD.md`](METHOD.md), [`NEW_SEARCH.md`](NEW_SEARCH.md) or [`crypto/METHOD.md`](crypto/METHOD.md): point in time,
plan first, fit on early years, one frozen test, and the bar of 0.05 divided by every idea so far.

It was put together from six separate lines of research, run side by side: published anomalies and their replication,
forced flows, crypto derivatives data, automated and model-driven idea generation, cross-market transfer and intraday
option microstructure, and alternative data with regime conditioning.

## 1. Why the search ran dry

- **The bar is not what binds; the true edge is.** India's bar (p below 0.000135) is a z of about 3.64. Over about six
  test years that asks for an annual Sharpe ratio of about 1.5 after costs, a little more once Newey-West and the block
  bootstrap are counted. One more idea moves the bar by less than 0.3%. Crypto's bar (about 0.0019) asks for a Sharpe
  of about 1.45 over a four-year test.
- **Published single anomalies are too weak.** A typical equity factor has a Sharpe of 0.3 to 0.8 (Jensen, Kelly and
  Pedersen). Returns fall about 26% out of sample and about 58% after publication (McLean and Pontiff), and data-mined
  signals keep about half their in-sample strength (Chen, Lopez-Lira and Zimmermann). A classic price, volume or option
  anomaly on Indian stocks can almost never reach 1.5 after costs, and nearly every such signal in the Chen and
  Zimmermann list has a round already (8 to 250).
- **Combining weak signals cannot fix that.** K signals with Sharpe s and average correlation ρ combine to at most
  s/√ρ. With s = 0.4 and ρ = 0.15 the ceiling is about 1.0. Rounds 50, 62, 88, 170, 229 and 251 to 253 combined or
  learned from parts with little edge, and failed as this predicts.
- **What can reach 1.5:** structures with a payoff built in (carry, basis, arbitrage, hedging flows), flows forced by a
  rule or a calendar, and data columns that no round has ever touched.

## 2. The methods

### 2.1 Tag the anomaly zoo, then translate it to unused data

1. Take the Chen and Zimmermann signal list and the 153 characteristics in Jensen, Kelly and Pedersen's 13 themes, and
   keep those that need only price, volume, options or open interest.
2. Tag every tested round with the codes it covers. The codes left untagged are candidates.
3. Translate codes to data the repo has not used: short interest to NSE's securities-lending (SLB) files, carry to
   crypto funding rates and basis, order flow to Binance taker volume.
4. Freeze one specification per idea from the paper, with no tuning, and count it before looking.
5. Halve the paper's Sharpe for decay and use liquid names only. Drop anything below about 1.2 after that.

Sources: Hou, Xue and Zhang, https://www.nber.org/papers/23394; Chen and Zimmermann,
https://www.federalreserve.gov/econres/feds/open-source-cross-sectional-asset-pricing.htm; Jensen, Kelly and
Pedersen, https://nber.org/system/files/working_papers/w28432/w28432.pdf; McLean and Pontiff,
https://econpapers.repec.org/RePEc:bla:jfinan:v:71:y:2016:i:1:p:5-32.

What it gave here: Indian price-only anomaly papers from 2018 to 2026 are thin, and the one credible arXiv paper
found (physical momentum) is already round 116. The method's value now is in pointing at new data columns.

### 2.2 Who is forced to trade, when, whatever the price

Start from the trader, not the price series. For each candidate answer:

1. Who is forced (index funds, margin-called traders, lock-in holders, perpetual-futures longs paying funding,
   short-gamma dealers)?
2. What forces them (a regulation, a margin schedule, an expiry, a fund mandate, a tax date)?
3. Can the date be known point in time from data in hand or an allowed site? Prefer dates that can be read off the
   bhavcopies themselves, such as a listing date or a contract that stops appearing.
4. How big is the forced trade against normal volume? The effect should grow with that ratio (a dose-response check).
5. Who is on the other side, and is the trade already crowded (index events are front-run by broker notes)?
6. Which leg can actually be filled? Shares without futures cannot be shorted overnight in India.
7. How would it be falsified: placebo dates, dose-response, and rule changes as natural experiments (the April 2022
   anchor lock-in change, SEBI's 2024 F&O criteria, the move of Nifty expiry to Tuesday in September 2025).

Sources: Lou, https://researchonline.lse.ac.uk/id/eprint/29310; Coval and Stafford,
https://www.nber.org/papers/w11357; stocks dropped from India's F&O segment (Agrawal, Subramanyam, Tantri and
Thirumalai), https://eprints.exchange.isb.edu/468/1/Agrawal_Subramanyam_Tantri_Thirumalai_2015.pdf.

### 2.3 Look for carry and arbitrage structures

The best-documented edges that survive costs pay a premium for providing something (leverage, liquidity, insurance)
rather than predicting direction. Option selling was this repo's closest family (rounds 9 and 119). The untouched one is
crypto funding and basis: perpetual-futures longs pay funding every few hours to hold leverage.

Sources: Schmeling, Schrimpf and Todorov, "Crypto carry", https://www.bis.org/publ/work1087.htm (carry above 10% a
year, driven by retail leverage demand, and high carry predicts crashes); He, Manela, Ross and von Wachter,
https://arxiv.org/abs/2212.06888 (a Bitcoin spot-perpetual arbitrage with a Sharpe of about 1.8 at retail fees, gaps
shrinking about 11% a year); Christin, Routledge, Soska and Zetlin-Jones,
https://www.andrew.cmu.edu/user/azj/files/CarryTrade.v1.0.pdf (Binance carry fell from about 33% to about 10% a year
after the July 2021 leverage cut); Chi, Hao, Hu and Ran, J. Futures Markets 2023,
https://ideas.repec.org/a/wly/jfutmk/v43y2023i8p1161-1180.html (basis is the strongest cross-sectional predictor of
crypto futures returns at daily frequency). Warnings: arXiv 2510.14435 reports Bitcoin carry negative in 2025, and an
independent 2023 to 2026 replication of a cross-sectional funding factor on 30 Binance perpetuals found an
out-of-sample net Sharpe of only 0.39 (https://bryanvine.github.io/alpha-research/paper2.html).

### 2.4 Transfer a cause from another market, not a pattern

1. Write the foreign paper's cause as a chain (dealers short gamma, so they hedge with the move, so the last half hour
   continues the day).
2. Check each link in India with data in hand. Indian retail traders mostly buy index options and close them the same
   day (Agarwal, Ghosh, Prabhala and Zhao, https://www.cfr-cologne.de/download/workingpaper/cfr-25-09.pdf), so the net
   option sellers are proprietary desks and foreign investors, which participant-wise open interest can confirm.
3. List the Indian rules that can break the chain (expiry days, the closing auction session from August 2026, STT
   changes, the January 2023 to March 2025 expiry-day distortions named in SEBI's Jane Street order).
4. Copy the paper's own test first, then build the trading rule.
5. Minute data in hand spans only 2021 to 2026, so such ideas fit on 2021 to 2023 and test on 2024 to 2026, a later
   split under rule 3 with only about 2.6 test years. They need large effects.

Execution point for every intraday Nifty idea: STT on options is charged on premium, so a synthetic future (long the
at-the-money call, short the put) closed before expiry costs far less per round trip than a Nifty future. Round 261's
intraday setups were costed on futures.

Sources: Baltussen, Da, Lammers and Martens, JFE 2021, https://pure.eur.nl/en/publications/hedging-demand-and-market-intraday-momentum/
(intraday momentum appears on days when hedgers are short gamma); Gao, Han, Li and Zhou, market intraday momentum,
https://alphaarchitect.com/2014/08/attention-prop-traders-the-first-half-hour-of-trading-predicts-the-last-half-hour/;
Lee, Ryu and Yang on KOSPI 200 option order imbalance, https://ideas.repec.org/a/eee/empfin/v62y2021icp294-314.html.

### 2.5 Condition on a stock trait, not on time

Scaling a weak edge by its volatility or switching it off in bad regimes doubles Sharpe in sample, but mostly fades in
real time: Cederburg and others tested 103 volatility-managed factors and found no gain over the unmanaged versions
(https://www.lehigh.edu/~xuy219/research/COWY.pdf); DeMiguel and others found a small one, 0.94 to 1.06 net. The more
robust kind conditions on a trait of each stock, such as how costly it is to short: Drechsler and Drechsler find eight
anomalies mostly vanish in the 80% of stocks that are cheap to short and are much larger in the costly ones
(https://www.nber.org/papers/w20282). Conditioning alone rarely lifts a Sharpe of 0.5 to 1.5, and a conditioning choice
must come from papers or fit years, never from a near miss's own test.

### 2.6 Generate ideas automatically, but count once and control memory

Recent pipelines have language models propose formulaic signals and models (R&D-Agent(Q),
https://arxiv.org/abs/2505.15155; AlphaAgent, https://arxiv.org/abs/2502.16789). Their reported information ratios
of 1 to 2 come without multiple-testing correction, and genetic-programming and Alpha158 baselines decayed to about
zero out of sample. AlphaEval (https://arxiv.org/html/2508.13174v1) found such factors fragile under small
perturbations. Language models also recall prices and headlines up to their training cutoff, and telling them to
ignore later data does not remove it (https://arxiv.org/abs/2504.14765), which matters because India's test years
overlap every current model's training data.

How to use it here:

1. Let the generator see only field names and a fixed grammar of operators; give it no tickers, dates or stories of
   what worked lately, and reject any idea justified by a 2021 to 2026 event.
2. Before any data is touched, rank-correlate each candidate signal with every tested round's signal on fit years and
   drop anything above about 0.5 with a failed round.
3. Screen on fit years only, with a nested inner holdout (for stock futures, fit 2016 to 2018, inner holdout 2019 to
   2020), querying the holdout a budgeted number of times
   (reusable holdout, https://arxiv.org/abs/1506.02629). Use the deflated Sharpe ratio
   (https://papers.ssrn.com/abstract=2460551) and the probability of backtest overfitting
   (https://papers.ssrn.com/abstract=2326253) on each batch, and drop a batch above 0.5.
4. Promote only candidates whose after-cost fit Sharpe is about 2.5 to 3, so the expected test Sharpe after the usual
   halving is about 1.5.
5. Freeze one deliverable (code, universe, fills, weights and signs fixed from fit years). A single ensemble, or the
   single frozen output of a search procedure, counts as one idea.

### 2.7 Learn from near misses, then send them to the paper record

The three closest India results all sell index premium: round 9's Nifty weekly hedged straddle (p 0.0033), round
119's Bank Nifty strangles in the last three days (p 0.0023) and round 262's 9:20 Nifty expiry straddle with a 50%
stop (p 0.003). They failed on power, not sign: each looks like a Sharpe of about 1.2 against the 1.5 needed, they
share one driver (the variance risk premium), and they are highly correlated, so holding them together adds little.
Under rule 3 any rule built on them goes to the paper record only. Rounds 66 and 136 (p about 0.06) are not near misses
at this bar.

### 2.8 Cheap alternative data

BigQuery costs below assume on-demand pricing of about $6.25 per TiB; every query is still dry-run first.

- **NSE SLB bhavcopies** (lending fee and quantity lent): the only public short-demand data in India, never used. They
  sit in NSE's archive (archives/slbs/bhavcopy) beside the F&O and share files; whether that archive still answers
  automated requests must be checked with one file, and if it refuses, the idea is dropped (no workarounds).
- **Binance futures data** (data.binance.vision, already allowed), confirmed by listing the archive on 23 December
  2026: USD-M funding rates in monthly files from 2020-01 for BTC (columns calc_time, funding_interval_hours,
  last_funding_rate; intervals of 8, 4 and 1 hours occur); "metrics" files of 5-minute rows (open interest, top-trader
  and all-account long/short ratios, taker long/short volume) from 2020-09-01 for BTC and mostly from 2021-12-01 for
  other coins; premium-index klines and futures klines from 2020-01; quarterly futures from the March 2021 contract;
  spot hourly klines from 2017-08. Delisted perpetuals are kept (LUNAUSDT, FTTUSDT), so universes can be built point in
  time without survivorship.
- **NOAA weather** (ghcn_d, noaa_gsod): Indian stations 2010 to 2026 for well under $1. Late reports and corrections are
  mixed into the history, so lag any signal by a week or more.
- **GDELT events** (gdelt-bq.gdeltv2.events_partitioned, a few columns): tens of GB, under $1. Use DATEADDED, never the
  event date.
- **Wikipedia pageviews**: the Wikimedia REST pageviews API (wikimedia.org is allowed) is free, against about $30 a round
  in BigQuery.
- **Not usable:** Google Trends in BigQuery keeps each day for 30 days and only the top 25 terms; exchange-flow on-chain
  signals need wallet labels the public tables do not have.

## 3. Screening before a round is counted

1. Write the mechanism first: who pays whom, and why it has not been arbitraged away.
2. Check it is new: list the closest tested rounds by number and, once a signal exists, its fit-year rank correlation
   with their signals.
3. Check the data covers the fit years (a data check), and count the idea even if that check fails.
4. Estimate the after-cost Sharpe from the source and halve it. Run it only if the halved figure is near the bar's
   Sharpe (1.5 India, 1.45 crypto).
5. Pool related variants into one counted idea where possible.

## 4. Candidate ideas, ranked

None of these repeats a tested round. Each names the closest round it must be told apart from.

### Crypto (separate count and bar)

| Rank | Idea | Data | Trade | Closest round | Main traps |
|---|---|---|---|---|---|
| 1 | Cash-and-carry funding harvest: long spot, short perpetual on coins whose trailing realised funding clears a cost hurdle fixed on fit years | Funding files, spot and futures klines, premium index | Market neutral, top 20 to 30 coins by point-in-time volume, held days to weeks | None (first market-neutral crypto idea); India 124 to 125 in spirit | Only already-settled funding; normalise to a per-hour rate; four legs of fees; squeezes on the short leg; yield shrinking since 2024; report Indian tax beside |
| 2 | Cross-sectional funding or basis factor across perpetuals, rebalanced daily, funding credited | Funding and premium-index files, about 1,000 perps including delisted | Long lowest, short highest tercile, held a day | C6 to C8 (spot momentum, low volatility), C10 (reversal) | Must add something beyond reversed momentum; squeezes in small coins; daily turnover |
| 3 | One pre-registered perpetuals ensemble (fixed short-horizon price and volume formulas plus funding, premium, open-interest change and taker ratio, equal-weight z-scores, signs from fit years) counted as one idea | All of the above | Daily dollar-neutral book, top ~50 perps | C6 to C8 | Fit 2020 to 2022 spans the 2021 bubble; fat tails in the bootstrap |
| 4 | Funding and basis crowding as a crash filter: hold BTC or ETH only while 7-day funding is below a fit-year percentile | Funding files, quarterly klines | Spot or perpetual, daily | C1, C3 | Must not be stacked on C1's 50-day rule; regime change after July 2021 |
| 5 | Leverage-flush reversal: buy after a bar with a large open-interest drop and a large price drop, hold 24 to 72 hours | Metrics 5-minute rows, futures hourly klines | Perpetuals, top coins | C2 (dips) | Use only bars already published; alts' metrics start Dec 2021, so a short fit |
| 6 | Shorting newly listed perpetuals (Miller 1977: shorting becomes possible), hedged with BTC | First date of each symbol's futures klines | Short 10 to 30 days | C9 (spot listings, long) | Negative funding paid by shorts; squeezes; listing announced a day ahead |

### India

| Rank | Idea | Data | Trade | Closest round | Main traps |
|---|---|---|---|---|---|
| 1 | SLB shorting-demand shift: short stock futures where quantity lent and lending fee both rose, long where both fell (Cohen, Diether and Malloy) | SLB bhavcopies from about 2013 (access to be checked first), F&O bhavcopies | Monthly long-short stock futures | 76, 124 (futures carry, the price of borrowing), 70, 92 | Futures already price the borrow, so test the demand shift, not the fee level; thin SLB market needs a coverage check; drop record-date months |
| 2 | Smart-beta and secondary index rebalances pooled (Nifty200 Momentum 30, Midcap150 Momentum 50, Low Vol 30, Alpha 50, Quality 30, Midcap150 and Smallcap250 reviews): from the day after the announcement to the effective close, and the reversal after | Change notices with press-release dates from niftyindices.com, share and F&O bhavcopies | Futures where they exist, matched against momentum peers | 35, 37, 45 (Nifty 50 and Next 50 changes) | Passive money mattered mainly from about 2022, so few rebalances; thin short side |
| 3 | Last half hour following the day's move only when hedgers are short gamma (Baltussen and others), traded through a synthetic future | Strike-level open interest and participant-wise positions from bhavcopies, minute option chains 2021 to 2026 | Synthetic Nifty future about 15:00 to 15:28; fit 2021 to 2023, test 2024 to 2026 | 261 (unconditional, futures costs) | The gamma sign may be negative almost every day; closing auction from August 2026; treat Jan 2023 to Mar 2025 expiry days separately |
| 4 | Intraday variance premium at 11:00 on expiry day: sell or buy the 0DTE straddle by its implied move against a forecast from 9:15 to 11:00 realised variance scaled by the intraday U-shape fitted on 2021 to 2023 | Minute option chains | Hedged straddle to 15:20 | 64, 114, 262 | Shares round 262's test years: disclose it |
| 5 | Drift after a stock is dropped from F&O (ISB study: about -4% around the exclusion, no reversal over 120 days) | F&O bhavcopies (no new far-month contract appears) | Short remaining futures against Nifty | 83, 137 (entrants), 36 (ban) | Detected after the announcement; exits cluster in few dates; control for past losers (38, 52, 121) |
| 6 | Delta-hedged stock straddles sorted by idiosyncratic volatility: sell high, buy low (Cao and Han, JFE 2013) | Stock options and futures in F&O bhavcopies, share files | Monthly, closed the day before physical settlement | 12, 13, 65, 109, 113, 123, 248 | Option spreads of 2% to 4% of premium; stale settles on thin strikes |
| 7 | Expiry-week unwind of in-the-money stock options before physical settlement: stocks with large net ITM call delta underperform from E-4 to E-1, puts the reverse | Strike-level open interest and settles in F&O bhavcopies | Stock futures, about 4 days a month | 57 to 60 (max pain), 140 to 143 (option-active in the expiry week) | Expiry weekday changes; twelve events a year |
| 8 | One fixed library of short-horizon formulaic signals on stock futures, signs from 2016 to 2020, equal weight, counted once | Share and F&O bhavcopies | 2 to 5 day holds, next-close fills | 49, 78, 179, 251 | Futures costs eat short-horizon edges; low odds |

Long shots, only if the list above is used up: shares returning from trade-for-trade to normal trading (series BE to
EQ, long only); buying after IPO anchor lock-in drops at day 30 and 90 (round 258 is closest); India-Pakistan and
India-China conflict intensity in GDELT events and defence futures; monsoon deficit and North India heat against rural
and power futures (only six test seasons); a market-wide share of option turnover in cheap out-of-the-money calls as a
weekly Nifty tilt (close to round 112, which did it stock by stock).

### Paper record only

A single short-volatility book of the three near misses (2.7), pre-registered now and run from January 2027, with
Bank Nifty on its monthly expiry. Its expected Sharpe is about 1.3 because the parts are highly correlated. It gathers
evidence; under rule 3 it cannot pass on 2021 to 2026.

## 5. Checked and dropped

- Crypto hour-of-day and funding-settlement windows: a daily round trip on perpetuals costs about as much as the
  whole gross edge.
- Crypto intraday time-series momentum (first half hour predicts the last): the edge per trade is below costs.
- On-chain address activity against price: unclear sign, and close to C5.
- Volatility-managed momentum in stock futures: momentum's test years are already seen (52, 66, 192).
- Genetic-programming search on stock futures: documented decay to zero, only four F&O fit years, and close to 88,
  188 and 253.
- China's T+1 overnight effects: China's T+1 is a trading rule and India's a settlement rule, so the cause does not
  carry over.
