#pragma once
// Event-driven market-making backtest against a replayed L3 book.
//
// Our quotes are virtual orders: they join the back of the real queue at their
// price and are filled only by real order flow that would have reached them
// under price-time priority:
//   * an execution of a real order *behind* us at our price fills us first;
//   * an execution at a price worse than ours means the aggressor swept our level;
//   * an incoming real order that crosses our quote and rests would have hit us;
//   * executions and cancels of orders *ahead* of us shrink our queue position.
// Orders and cancels reach the book only after a configurable latency, and every
// decision uses events strictly before the decision time (no look-ahead).
// Limitation: our orders never change the real flow (no reaction/impact).
#include <cstdint>
#include <vector>

#include "tickforge/types.hpp"

namespace tf {

// MicroPrice: GLFT offsets around a fair value mid + adj(spread, imbalance) instead
// of the mid, where adj is a lookup table fitted on earlier data (e.g. Stoikov's
// 2018 micro-price). With `adverse_threshold` > 0 it also stops quoting the side
// the table says is about to be picked off (an adverse-selection guard).
enum class Policy : std::int32_t { Symmetric = 0, AvellanedaStoikov = 1, GLFT = 2, MicroPrice = 3 };

struct BacktestConfig {
  Timestamp start_ns = 0;
  Timestamp end_ns = 0;
  Timestamp requote_ns = 100'000'000;  // 100 ms decision grid
  Timestamp latency_ns = 100'000;      // 100 us order-to-book latency
  Policy policy = Policy::Symmetric;
  double gamma = 0.1;        // risk aversion, 1/$
  double k = 100.0;          // fill-intensity decay, 1/$
  double A = 1.0;            // fill-intensity scale, 1/s
  double half_spread = 0.01; // symmetric baseline, $
  double sigma_init = 0.01;  // $/sqrt(s)
  double sigma_halflife_s = 300.0;
  Qty order_size = 100;
  int max_inventory_lots = 10;
  double maker_rebate = 0.0;  // $/share received for passive fills
  double taker_fee = 0.003;   // $/share paid when liquidating
  Price tick = kCentTick;
  bool liquidate_at_end = true;
  // Policy::MicroPrice only. fair_adj[(s-1)*imb_bins + b] in $, for a spread of s
  // ticks (s capped at spread_states) and level-1 imbalance bin b of
  // Qb / (Qb + Qa) split into imb_bins equal bins.
  std::vector<double> fair_adj;
  int imb_bins = 0;
  int spread_states = 0;
  double adverse_threshold = 0.0;  // $; 0 disables side pulling
};

#pragma pack(push, 1)
struct FillRecord {
  Timestamp ts;
  std::int64_t price;
  std::int64_t qty;
  std::int64_t inventory_after;
  double mid;        // $ at the fill, before the triggering event
  std::uint8_t side; // our side
  std::uint8_t pad[7];
};
struct MarkRecord {
  Timestamp ts;
  double mid;
  double sigma;
  double cash;
  std::int64_t inventory;
  std::int64_t bid;  // our live/target bid price (0 = none)
  std::int64_t ask;
};
#pragma pack(pop)

struct BacktestResult {
  std::vector<FillRecord> fills;
  std::vector<MarkRecord> marks;
  double cash = 0.0;               // includes rebates and liquidation
  double rebates = 0.0;
  double fees = 0.0;
  double liquidation_cost = 0.0;   // vs mid, $ (positive = cost)
  std::int64_t final_inventory = 0; // before liquidation
  double final_mid = 0.0;
  std::int64_t volume = 0;
  double pnl = 0.0;                // cash + inventory * mid after liquidation step
};

BacktestResult run_backtest(const Event* events, std::size_t n, const BacktestConfig& cfg);

}  // namespace tf
