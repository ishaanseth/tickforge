#pragma once
// Queue-reactive simulator of the best bid and ask queues of a large-tick stock
// (Huang, Lehalle & Rosenbaum 2015, "model I"), with event sizes that depend on
// the queue (the size-aware variant of Bodor & Carlier 2024).
//
// Each best queue, measured in shares and binned by `bin_shares`, receives limit
// orders (L), cancellations (C) and market orders (M) as Poisson streams whose
// rates depend only on its own current bin:  lambda_type(bin(q)). Sizes are drawn
// from the empirical sizes observed for that (type, bin). When a queue empties
// the price moves one tick towards it with probability `theta`, and both queues
// are redrawn from the empirical sizes seen right after a price change (optionally
// split by role, see reinit_new/reinit_old); with
// probability 1 - theta only the emptied queue is redrawn at the same price.
// The spread is held at one tick, which suits stocks that spend most of the day
// at a one-tick spread (check that on the data before using this).
#include <cstdint>
#include <vector>

namespace tf::qr {

enum Type : int { kLimit = 0, kCancel = 1, kMarket = 2 };

struct Model {
  int bins = 0;
  double bin_shares = 100.0;
  std::vector<double> rates;              // 3*bins, rates[type*bins + b], per second
  std::vector<std::int64_t> sizes;        // pooled empirical sizes
  std::vector<std::int64_t> size_offset;  // 3*bins + 1 offsets into `sizes`
  std::vector<std::int64_t> reinit;       // queue sizes right after a price change
  // Optional split of `reinit` by role after a move (both empty = use `reinit`):
  // `reinit_new` is the queue that formed at the price the move vacated (the side
  // the price moved into), `reinit_old` the queue that was already standing.
  std::vector<std::int64_t> reinit_new;
  std::vector<std::int64_t> reinit_old;
  double theta = 1.0;
  double tick = 0.01;                     // $
  [[nodiscard]] bool valid() const;
  [[nodiscard]] int bin(std::int64_t q) const;
};

struct Path {
  std::vector<double> grid_mid;        // mid at each grid time
  std::vector<std::int64_t> grid_bid_q;
  std::vector<std::int64_t> grid_ask_q;
  std::vector<double> change_times;    // times of mid changes (s)
  std::vector<std::int8_t> change_sign;
  std::int64_t events = 0;
  std::int64_t counts[3] = {0, 0, 0};
};

// Simulates [0, T] seconds, sampling the state every `step` seconds.
Path simulate(const Model& m, double mid0, double T, double step, std::uint64_t seed);

}  // namespace tf::qr
