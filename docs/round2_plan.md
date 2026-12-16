# Round 2: strategy ideas, written down before fitting

Written on 16 Dec 2026, before any of the data below was looked at for these
ideas. Round 1 (a queue-aware market maker, a logistic taker and a sweep
catcher) found nothing that survived its test; see the README. This file fixes
what round 2 tries, how each idea is tuned, and how the final test is judged,
so the result cannot be steered after the fact. Any change after this commit is
listed at the bottom with its reason.

## Data

Nasdaq posts more full TotalView-ITCH 5.0 days than the seven used so far.

| Role | Days |
|---|---|
| Fit (tune every idea here only) | 2019-01-30, 2019-03-27, 2019-07-30, 2019-08-30, 2019-10-18, 2019-10-30, 2019-12-30, 2020-01-30 |
| Test (read once, after the rules are frozen) | 2021-07-13, 2021-08-13, 2025-12-08 to 2025-12-12, 2025-12-16 to 2025-12-18, 2026-05-15, 2026-05-18, 2026-06-12 |

The 28 Nov 2025 file is a half day and is left out. The test days are later than
every fit day, so the test is also a test of whether an edge outlived a change
in the market. `tf_scan` reads every stock's book on each day and writes the
auction imbalance messages, the crosses and top-of-book snapshots that the ideas
below use. It was run on all days at once; nothing from a test day is read
before the freeze commit.

## Costs, charged on every trade

- Taking liquidity: $0.0030 a share, on both legs. This is the access-fee cap
  that applied through 2025 and is used for 2026 too, which can only overstate
  costs.
- Closing cross: $0.0016 a share (the highest, smallest-member tier of Nasdaq's
  current price list for market-on-close and limit-on-close orders; imbalance-only
  orders are cheaper at $0.0011, so this overstates costs). Opening cross:
  $0.0015 a share.
- SEC Section 31 fee on sales at the rate on that date: $13.00, $20.70 or $22.10
  per million in 2019-20, $5.10 in 2021, $0 from 14 May 2025, $20.60 from 4 Apr 2026.
- FINRA trading activity fee: $0.000119 a share sold through 2021, $0.000200 after
  (above any published rate, to be safe).
- No rebate of any kind.

## The ideas

Seven ideas were counted when this file was first committed, including the three
from round 1. An eighth was added before any fitting (see the end), so the final
test is judged against eight.

### 1. Closing auction imbalance (new)

From 15:50 Nasdaq publishes, every second, how many shares in the closing cross
are unmatched and on which side, with the price the cross would happen at now
("near price") and with closing orders only ("far price"). If buyers are
unmatched, the cross tends to print above the continuous market.

- At a decision time, read each stock's first imbalance message at or after it,
  and the book 1 ms later.
- If the imbalance is on the buy side, buy at the ask (walking up to 3 levels);
  on the sell side, sell at the bid. Close the position in the closing cross at
  the cross price.
- Before 15:55 the exit is a market-on-close order and always executes. From
  15:55 only imbalance-only orders are accepted; such an order executes only if
  the final imbalance is still on the side we offset and at least our size.
  Otherwise the position is closed after the cross at the continuous bid (or ask)
  minus a tick, paying the taker fee.
- Size: up to the shares in the top 3 levels, at most 10% of the imbalance, and at
  most Q shares.
- Grid: decision time {15:50:05, 15:52:00, 15:54:30, 15:57:00, 15:59:00,
  15:59:45}; signal price {near, far, reference}; minimum expected edge (signal
  price minus entry price, in basis points) {0, 5, 10, 20, 40, 80}; minimum
  imbalance as a share of paired shares {0, 0.1, 0.5, 1, 3}; Q {100, 500, 2000};
  price between $5 and $1,000.

### 2. Opening auction imbalance (new)

The same idea for the opening cross, at 9:28:05, 9:29:00 and 9:29:45, entering in
the pre-market book and closing in the opening cross (imbalance-only orders,
same fill rule). Same grid otherwise.

### 3. Index lead-lag (new)

When QQQ (or SPY) moves and a large stock has not yet followed, buy or sell the
stock and hold for a fixed time.

- 100 ms top-of-book snapshots of the ETFs and about 25 large stocks.
- Signal: leader return minus stock return over the last W seconds.
- Trade when the signal exceeds θ basis points, at the next snapshot's ask or bid
  (100 ms latency), hold H seconds, exit at the then bid or ask. One position per
  stock at a time, 100 shares.
- Grid: leader {QQQ, SPY}; W {0.5, 1, 2, 5}; θ {2, 4, 8, 16}; H {1, 5, 30, 120}.

### 4. Intraday flow momentum or reversal (new)

- 1 s snapshots of about 200 liquid stocks and ETFs.
- Every minute from 10:00 to 15:30, rank stocks by one of: return, signed volume
  as a share of volume, or level-1 order-flow imbalance over the last W minutes.
- Buy the top k and sell the bottom k (or the reverse, for reversal), $10,000 each,
  at the next second's ask or bid; exit after H minutes at the bid or ask.
- Grid: feature {return, signed volume, OFI}; direction {momentum, reversal};
  W {1, 5, 15, 30}; k {1, 3, 10}; H {5, 15, 30, 60}.

### 5-7. Round 1

The queue-aware market maker, the logistic 5 s taker and the sweep catcher are
counted here because they were tried; they are not retested.

## How each idea is tuned and judged

1. Every grid point of each idea is run on the 8 fit days.
2. A grid point qualifies if it trades on at least 6 of the 8 fit days, averages
   at least 20 trades a day, and is profitable after costs on at least 6 of the 8
   days. Among those, the one with the highest median daily profit is frozen for
   the idea. An idea with no qualifying point is reported as failing on the fit
   days and is not tested.
3. The frozen rules are committed before any test day is read.
4. Each frozen rule is run once on the 13 test days. It counts as making money only
   if its total test profit is positive, it is profitable on more than half the
   test days, and a one-sided t-test of daily profit gives p below 0.05 / 8 (eight
   ideas tried in total, see the end). Results that miss this bar are reported as they are.
5. Whatever the outcome, every frozen rule's test result is reported, including
   the ones that lose.

## Changes after this commit

Written on 16 Dec 2026 after the first fit day (2019-01-30) had been scanned and the
code had been checked on it, before the rest of the fit was run and before any test
day was read.

1. **An eighth idea, added because the first four may all fail: late-day momentum or
   reversal, closed in the closing cross.** Published work finds that the market's last
   half hour tends to continue the day's earlier move (Gao, Han, Li and Zhou, Journal
   of Financial Economics 129(2), 2018); this idea asks whether that holds across
   single stocks, and allows the reverse. At 15:00, 15:30, 15:45 or 15:50, rank
   the names of the 1 s list by their return since the open or over the last 60 or 30
   minutes; buy the top k and sell the bottom k (or the reverse), $10,000 each, at the
   next second's ask or bid, and close with a market-on-close order at the closing
   cross price, paying the taker fee to enter and the cross fee to leave. k is 10 or
   25. Only stocks with a Nasdaq closing cross can be traded (NYSE-listed names close
   on NYSE). 48 grid points; same tuning rule. The test bar becomes p below 0.05 / 8.
2. **Closing imbalance messages start at 15:55 in these files**, once a second, not
   at 15:50. So the three decision times before 15:55 all act on the 15:55:00 message
   and, being after the 15:55 market-on-close cut-off, exit with imbalance-only
   orders. They stay in the grid; they are the same rule three times.
3. `tf_scan` stores the book after an imbalance message only when the imbalance is
   on the buy or sell side and at least 500 shares, so smaller imbalances are never
   traded.
4. If a position cannot be closed in the cross and there is no quote to leave at
   either, it is charged a 1% loss.
5. Lead-lag trades every name of the 100 ms list that is not an ETF.
6. Flow: signed volume and order-flow imbalance are divided by the shares traded in
   the same window so that names of different size can be ranked together; a
   decision is skipped when its exit would fall after 16:00.
7. Days are now fetched in 256 MB byte ranges, because long downloads kept being
   cut off. This does not change the data (the md5 of each file is recorded).
