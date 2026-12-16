#pragma once
// Order-flow features on a regular clock grid, computed in one pass over the
// event stream with the replayer.
//
// For each grid interval (g[i-1], g[i]] ... strictly: events with
// g[i-1] <= ts < g[i] belong to interval i, and the snapshot of interval i is the
// book after every event with ts < g[i]. Nothing in row i depends on an event at
// or after g[i], so row i can be used to make a decision at time g[i].
//
// Multi-level order-flow imbalance (Cont, Kukanov & Stoikov 2014 for level 1;
// Xu, Gould & Howison 2018 for deeper levels). With b_m, B_m the price and size of
// the m-th best bid (a_m, A_m for asks) before (-) and after (+) a book change:
//
//   e_m = 1{b_m+ >= b_m-} B_m+  -  1{b_m+ <= b_m-} B_m-
//       - 1{a_m+ <= a_m-} A_m+  +  1{a_m+ >= a_m-} A_m-
//
// and OFI_m over an interval is the sum of e_m over the changes inside it. An
// empty level counts as size 0 at price 0 (bids) or +inf (asks).
#include <cstdint>
#include <vector>

#include "tickforge/types.hpp"

namespace tf {

struct GridFeatures {
  std::size_t rows = 0;
  std::size_t levels = 0;
  // rows x (4*levels): bid_px[L], bid_sz[L], ask_px[L], ask_sz[L] (1e-4 $ / shares).
  std::vector<std::int64_t> book;
  // rows x levels: multi-level OFI summed over the interval (shares).
  std::vector<double> ofi;
  // rows: visible + hidden executions by aggressor side (shares) and counts.
  std::vector<std::int64_t> buy_volume;
  std::vector<std::int64_t> sell_volume;
  std::vector<std::int32_t> buy_trades;
  std::vector<std::int32_t> sell_trades;
  // rows: number of book events (adds, cancels, executions) in the interval.
  std::vector<std::int32_t> events;
};

GridFeatures grid_features(const Event* events, std::size_t n, const Timestamp* grid, std::size_t m,
                           std::size_t levels);

}  // namespace tf
