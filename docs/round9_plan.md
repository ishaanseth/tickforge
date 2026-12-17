# Round 9 plan: the hedged straddle on Bank Nifty and on weekly options

Written and committed before any new option price was downloaded. The only option prices read so far are round 7's Nifty monthly files; no Bank Nifty option and no weekly option has been read.

## Why this round

The closest rule in eight rounds is round 7's delta-hedged straddle: sell the at-the-money Nifty straddle the day after a monthly expiry, hedge its direction every day with Nifty futures, and hold it to expiry. It earned 2.9% a year of notional on 2017 to 2026 with p = 0.012, short of the bar. Round 8 also showed how easily a wrong number can look like a pass, so this round changes nothing about the rule. It runs the frozen rule, with no fit and no choices, on option series it has never seen:

- Bank Nifty's monthly options, the most traded index options in India for most of the decade.
- Weekly options, where the premium option buyers pay is said to be largest because short-dated options are bought most as lottery tickets (Kumar 2009 on lottery demand; Carr and Wu 2009 and Bakshi and Kapadia 2003 on the premium itself).

A pass would show a premium for bearing crash risk that exists in India, not a free lunch, and the write-up will say so.

## The goal and the bar

Rounds 1 to 8 made 53 tests. Round 9 adds 4, so **57 tests**, and a rule passes only if, on its test window:

- its mean monthly return is positive,
- it makes money in more than half the calendar years, and
- its one-sided Newey-West p-value (6 lags, monthly returns) is below **0.05 / 57 = 0.000877**.

There is no fit and no grid. Every setting is round 7's frozen rule (`results/round7/frozen.json`: enter after expiry, hedge daily).

## Data

- **Option prices:** NSE's daily F&O bhavcopy files from `nsearchives.nseindia.com` (old format to early July 2024, NSE's new format after), for every trading day from 1 May 2016 to 16 December 2026. From each, index options (`OPTIDX` / `IDO`) on `NIFTY` and `BANKNIFTY` are kept: expiry, strike, call or put, close and contracts traded. Round 7's files are reused where they exist. An option counts as priced only if it traded and its close is positive.
- **Expiry dates come from the files themselves:** every expiry date that a symbol's options carry in any file is an expiry of that symbol. The monthly contract is the latest expiry in a month. Weekly expiries are all of them.
- **Index closes:** Nifty 50 and Nifty Bank from round 5's Yahoo download (ending 16 Dec 2026), on NSE trading days. Options are settled against the index close on expiry day.

## What is traded

Exactly round 7's rule 47: sell the call and the put at the strike nearest the index close at the close of the first trading day after the previous expiry, hold to expiry, and hold index futures against the straddle's delta, reset at every close from Black-76 deltas at the implied volatility of the entry price. The futures pay round 5's charges (Bank Nifty's slippage is round 5's 0.015%) and 5% a year of carry.

- **Monthly:** the previous expiry is the previous monthly expiry; the contract is the next monthly one.
- **Weekly:** the previous expiry is the previous expiry of any kind; the contract is the next expiry of any kind. A period whose entry day is its expiry day is skipped.

Returns are per rupee of index notional per period. A month's return is the sum of the returns of the periods that expire in it.

## Costs, at 2026 rates

Round 7's option charges unchanged (0.15% STT on premium sold and on intrinsic value bought, NSE, stamp and SEBI charges with GST, slippage of 1% of the premium or Rs 0.50 a point at entry), with brokerage of Rs 20 an order spread over one lot: 75 units for Nifty, 30 for Bank Nifty. The test also reports twice all costs.

## The four tests

54. **Bank Nifty monthly hedged straddle:** expiries from January 2017 to November 2026, round 7's test window.
55. **Bank Nifty weekly hedged straddle:** from the first weekly Bank Nifty expiry in the files to the last (Bank Nifty weeklies stopped in November 2024).
56. **Nifty weekly hedged straddle:** from the first weekly Nifty expiry in the files (expected February 2019) to the last on or before 16 December 2026.
57. **All three together:** each month, the average of the months' returns of 54, 55 and 56 that exist that month, from the first month of 55 to December 2026.

## Judged

Each rule is hedged every day, so it is judged on its own return: **beta is fixed at zero**. As checks the test reports the beta estimated on the test months against Nifty futures and the return beyond the market with it, the first and second halves of each window, twice the costs, the worst month and the share of periods skipped.

## Data check, before any rule is run

- Periods with no priced straddle at the chosen strike, or a missing index close between entry and expiry, are counted for each test. If more than 5% of a test's periods are skipped, that test is reported as not run.
- A zero-skill check on every test: the same book run with the option P&L replaced by zero must earn minus its hedge costs and nothing else, so the hedge cannot add carry or any other free return. If it does not, round 9 stops.

## What this round cannot show

- **Closing prices are not fills.** Weekly at-the-money options trade with tight spreads, but 1% of the premium is still an assumption.
- **Returns per rupee of notional, not of margin.** Margin on a hedged short straddle is roughly 10% to 15% of notional.
- **SEBI's November 2024 changes** (fewer weeklies, larger lots, margin on expiry day) are not modelled beyond the series stopping when NSE stopped listing it.

## Amendment before any download (17 December 2026)

Written while coding, before any new file was downloaded or any rule was run.

- **The zero-skill check is replaced by a reproduction check.** A delta-hedged book with the options removed still holds futures, so it can make or lose money and is no test of anything. Instead, round 9's code is run on Nifty's monthly expiries from January 2017 to November 2026 and must reproduce round 7's rule 47 period for period (the same expiry months and the same returns to 1e-12). If it does not, round 9 stops. Unit tests also check that round 9's hedge equals round 7's on simulated prices, and round 7's test that the hedge earns only carry when the price never moves still stands.
- **Weekly periods are those whose two expiries are at most 10 calendar days apart.** This is how "from the first weekly expiry to the last" is found in the files; before weeklies began and after Bank Nifty's stopped, consecutive expiries are a month apart and drop out.

## Second amendment, after the data check and before the test (17 December 2026)

The reproduction check failed at first: round 9's code gave 118 months where round 7 had 119. No Bank Nifty or weekly result had been looked at. Two causes were found, both in how a contract's dates are read, and both are fixed before the test:

- **Round 9 chose monthly expiries wrongly.** It took the last expiry traded in each month, which in April 2025 was a weekly moved from 1 May to 30 April for a holiday. It now follows round 7's own rule: after each monthly expiry, sell the latest contract of the next month listed in that day's file, and end the period on the actual expiry nearest that contract's listed date.
- **Contracts moved for a holiday after they were listed** keep their old date in earlier files (June 2023's monthly was listed for 29 June and expired on 28 June). A period's contract is now the listed expiry within 3 calendar days of the actual expiry, for weeklies too.

After the fix, round 9 reproduces round 7 exactly in 117 of 119 months. The other two are round 7's own error, which this check found: on 28 March 2025 the latest April contract listed was the one dated 30 April, round 7 sold it but settled it at the 24 April close, and so entered May's straddle on 25 April instead of 2 May. Round 9 holds that contract to 30 April. The two months are named in the code and in `results/round9/data_check.json`. Round 7's reported result is not changed; the README notes the error (−1.9% instead of −2.1% in April 2025 and −0.8% instead of −0.9% in May 2025, so round 7 was flattered very slightly).
