#pragma once
// Event-driven, queue-aware passive market maker replayed against a real L3 book.
//
// The 100 ms quoting backtest (backtest.hpp) re-centres quotes around a model
// price. On large-tick stocks that is the wrong question: the spread is almost
// always one tick, so the only decisions are *whether* to stand in the queue at
// each price and *when to leave it*. The value of a resting order comes from its
// place in the queue (Moallemi & Yuan 2016, working paper) and the risk from being the last
// order filled before the level empties (Lehalle & Mounjid 2017). This module
// models exactly that:
//
//   * every decision is taken on the book as it stands after a real event, and
//     reaches the exchange `latency_ns` later (places and cancels alike; an order
//     whose cancel is in flight can still be filled);
//   * orders can rest at up to `levels` prices per side and keep their queue
//     priority when the touch moves away and back;
//   * a touch order is placed only while the level-1 imbalance favours it
//     (`join_imb`) and cancelled once the imbalance turns against it (`keep_imb`)
//     or once it would be among the last orders left at its price (`guard_*`);
//   * fills follow price-time priority exactly as in backtest.hpp; a hidden
//     execution fills us only when it prints strictly through our price (one at our
//     price leaves the displayed queue in place on real data, so it is not ours);
//   * cash flows include the maker rebate, the taker fee on the final flatten,
//     the SEC Section 31 fee and the FINRA TAF on every sale.
//
// Limitation, as everywhere in this repo: our orders never change real flow.
#include <cstdint>
#include <vector>

#include "tickforge/types.hpp"

namespace tf {

struct QueueMakerConfig {
  Timestamp start_ns = 0;  // first decision
  Timestamp end_ns = 0;    // stop and flatten
  Timestamp latency_ns = 100'000;
  Qty order_size = 100;
  int max_inventory_lots = 5;  // |inventory| + resting size on that side never exceeds this
  int levels = 1;              // prices per side we stand at: touch, touch-1 tick, ...
  int max_spread_ticks = 1;    // open new touch orders only when the spread is this tight
  // Level-1 imbalance I = Qbid / (Qbid + Qask), read from the side of the order:
  // for a bid it is I, for an ask it is 1 - I.
  double join_imb = 0.0;  // place a new touch order only when its side's share >= this
  double keep_imb = 0.0;  // cancel a touch order once its side's share < this
  double inv_skew = 0.0;  // per lot of inventory, raise the thresholds on the side that adds to it
  // Join a touch only while its real queue is at most this many shares (0 = any size):
  // a short queue means a place near the front once others arrive behind us.
  Qty max_join_queue = 0;
  // Fill guard: cancel a touch order once it is near the front (at most `guard_ahead`
  // shares ahead) with fewer than `guard_behind` real shares behind it, i.e. when the
  // next fill would likely be the one that empties the level. 0 disables it.
  Qty guard_ahead = 0;
  Qty guard_behind = 0;
  double maker_rebate = 0.0;   // $/share credited on passive fills
  double taker_fee = 0.003;    // $/share for the final flatten
  double sec_fee_rate = 0.0;   // $ per $ of sales (Section 31), e.g. 20.70e-6
  double taf_per_share = 0.0;  // $/share sold (FINRA TAF), e.g. 0.000119
  Price tick = kCentTick;
  bool liquidate_at_end = true;
  Timestamp mark_every_ns = 60'000'000'000;  // P&L path sampling
};

#pragma pack(push, 1)
struct QMFill {
  Timestamp ts;
  std::int64_t price;
  std::int64_t qty;
  std::int64_t inventory_after;
  double mid;      // $ just before the event that filled us
  double mid_1s;   // $ one second later (NaN if the session ended first)
  double mid_10s;  // $ ten seconds later
  double ahead_at_entry;  // shares ahead of us when the order reached the book
  std::uint8_t side;
  std::uint8_t touch;  // 1 if the order was at the touch when it arrived
  // 0 = an order behind us traded at our price, 1 = a worse price traded (sweep),
  // 2 = a contra order priced through us rested, 3 = hidden execution through us.
  std::uint8_t source;
  std::uint8_t pad[5];
};
struct QMMark {
  Timestamp ts;
  double mid;
  double cash;  // after rebates and fees so far
  std::int64_t inventory;
};
#pragma pack(pop)

struct QueueMakerResult {
  std::vector<QMFill> fills;
  std::vector<QMMark> marks;
  double cash = 0.0;
  double rebates = 0.0;
  double fees = 0.0;  // taker fee + SEC + TAF
  double liquidation_cost = 0.0;
  std::int64_t final_inventory = 0;  // before the flatten
  double final_mid = 0.0;
  std::int64_t volume = 0;
  std::int64_t orders = 0;
  std::int64_t cancels = 0;
  double pnl = 0.0;
};

QueueMakerResult run_queue_maker(const Event* events, std::size_t n, const QueueMakerConfig& cfg);

}  // namespace tf
