#pragma once
// Hawkes-driven synthetic L3 market.
//
// A 6-type Hawkes process (market buy, market sell, limit bid, limit ask,
// cancel bid, cancel ask) drives a real MatchingEngine; every book change is
// written out as a normalised Event, exactly as tf_extract would emit from an
// ITCH file. Used for tests, CI and benchmarks without any download.
#include <cstdint>
#include <vector>

#include "tickforge/hawkes.hpp"
#include "tickforge/types.hpp"

namespace tf {

namespace flow {
inline constexpr int kMarketBuy = 0;
inline constexpr int kMarketSell = 1;
inline constexpr int kLimitBid = 2;
inline constexpr int kLimitAsk = 3;
inline constexpr int kCancelBid = 4;
inline constexpr int kCancelAsk = 5;
inline constexpr int kDim = 6;
}  // namespace flow

struct SyntheticConfig {
  hawkes::Params flow;           // must have dim == 6
  double horizon_s = 600.0;
  std::uint64_t seed = 1;
  Price start_mid = 100 * kPriceScale;
  Price tick = kCentTick;
  int init_levels = 10;
  Qty init_level_qty = 500;
  Qty lot = 100;
  double p_improve = 0.4;        // chance a limit order improves a >1-tick spread
  double depth_geom_p = 0.55;    // P(depth == 0) for passive placement, geometric
  double lo_size_geom_p = 0.5;   // lots per limit order ~ 1 + Geom(p)
  double mo_size_geom_p = 0.6;   // lots per market order ~ 1 + Geom(p)
  double partial_cancel_p = 0.2; // share of cancels that are partial
  int cancel_window_levels = 5;  // cancels hit orders within this many levels of best
  Timestamp start_ns = 9LL * 3600 * 1'000'000'000 + 30LL * 60 * 1'000'000'000;
};

std::vector<Event> generate_synthetic(const SyntheticConfig& cfg);

}  // namespace tf
