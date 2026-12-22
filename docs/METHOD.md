# The method, from round 63 on

Rounds 1 to 62 followed the same order: plan committed first, then code and tests, a data check, a fit on early
years, a frozen rule, and one test on later years. A review after round 62 found two ways the old rules let the
future leak in. These rules close them. Every plan from round 63 on states that it follows them.

## 1. Trade at the next close

A signal may use only what was published by the close of day t (NSE's end-of-day files for day t, and anything
earlier). Its trades are made at the close of day t + 1 or later. The data here are daily closing prices, so a
trade at the very close the signal was read from cannot be filled in practice.

Round 62's parts B and C broke this rule: they ranked shares on the close they traded at. Under this rule its book
earns 5.8% a year on 2021 to 2026, with a p of 0.00055 against a bar of 0.000397, so **round 62 does not pass
under these rules** ([`results/round62/rejudged.json`](../results/round62/rejudged.json)). Its paper record keeps
running, and shows the next-close book beside the book as frozen.

## 1b. Trades at the next open (from round 250)

A round may also trade at the open of day t + 1 on a signal that uses only what was published by the close of day
t. NSE's pre-open session for day t + 1 starts the next morning, after every file of day t is out, so such a trade
can be placed in practice. The open of day t + 1 is never part of that trade's own signal. A position opened at an
open and closed at the same day's close pays that day's intraday charges, as each plan sets out.

## 2. Only what was known that day

Universes come from that day's own files (shares listed, futures and options trading), never from today's lists.
Corporate actions are handled with what the files said on the day. Look-back windows end at day t. Any table that
is revised later (index weights, holdings, fundamentals) is used as first published, or not at all.

## 3. No choosing from the test years

The years 2021 to 2026 have now been looked at by many rounds. A new idea may be tested on them only if its plan
shows where it came from (a paper, a fit-year result, or reasoning written before any look) and that no earlier
test on those years shaped it. An idea that builds on an earlier round's test result, or on a component picked
because of one, cannot pass on the same test years: it goes straight to the paper record instead.

## 4. The pass bar

A test passes only if all of these hold, as before plus two:

- a positive mean, more than half its calendar years up, and a one-sided Newey-West p (6 lags) below 0.05 / N,
  where N counts every idea and test so far;
- a one-sided p from a circular block bootstrap of the monthly returns (blocks of 6 months, 20,000 draws) also
  below 0.05 / N;
- at 1.5 times the costs, the mean is still positive with a one-sided p below 0.05.

Twice the costs, the two halves of the test and the long and short sides are reported, as before.

## 5. What a pass means

A pass is still a backtest. It becomes a rule worth money only after a paper record on months nobody had seen,
like round 62's in [`paper/round62/`](../paper/round62/).
