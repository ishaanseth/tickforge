# The search from round 250: a new approach

Rounds 1 to 249 tried 339 ideas, one or two at a time, mostly monthly books of stock futures or index timing rules,
and none passed. From round 250 the search changes how it picks and builds ideas. The rules of
[`METHOD.md`](METHOD.md) do not change: point in time, plan first, fit on the early years, one frozen test on January
2021 to November 2026, and the same bar of 0.05 divided by every idea so far.

## What changes

1. **Fewer, stronger bets.** Every idea raises the bar for every later one, so a weak idea costs the search even when
   it fails. A new idea is run only if its sources or its own reasoning suggest it could reach a Sharpe ratio of
   about 1.5 after costs, which is what the bar now asks of six test years. That screen is made from papers and
   reasoning before any look at the data, so it spends nothing.
2. **New holding periods.** The old search held positions for a month, or for one night in index options. Daily
   share files carry each day's open as well as its close, so positions can be held only during the session (from
   the opening auction to the close) or only overnight, and rebalanced every day. Breadth is what makes a high
   Sharpe ratio possible: a small daily edge spread over 100 or more shares adds up quickly, if it beats the costs.
3. **Models trained only on earlier years, many signals at once.** Instead of one signal per round, a round may
   combine a fixed list of ordinary price and volume measures in a model that is retrained each January on
   everything before it and never sees the year it predicts. The list of measures is set from papers before the
   round runs, and is not picked from any earlier round's test.
4. **Costs that match the holding period.** A position opened and closed in the same session pays India's intraday
   charges (STT of 0.025% on the sale), not the 0.1% each way of a delivery trade, plus a fixed allowance for
   slippage.

## What stays

- Every round plans first, in its own commit, then code and tests, a data check, a fit on early years, a frozen
  rule, and at most one test on 2021 to November 2026.
- The bar: rule 4 of [`METHOD.md`](METHOD.md), with N counting every idea, these included.
- NSE and BSE refuse automated downloads; the search does not get around that.
- A result is reported as it comes out. A near miss is a miss.
