#pragma once
#include "tickforge/synthetic.hpp"

namespace tftest {

// A stationary 6-d flow used across tests: self-exciting market orders,
// market orders exciting same-side cancels and opposite-side limit orders.
inline tf::hawkes::Params default_flow() {
  tf::hawkes::Params p;
  p.dim = tf::flow::kDim;
  p.mu = {3.0, 3.0, 10.0, 10.0, 8.0, 8.0};  // events per second
  p.alpha.assign(36, 0.0);
  p.beta.assign(36, 20.0);
  auto a = [&](int i, int j, double v) { p.alpha[static_cast<std::size_t>(i * 6 + j)] = v; };
  a(0, 0, 6.0); a(1, 1, 6.0);           // MO self-excitation
  a(0, 1, 1.0); a(1, 0, 1.0);
  a(2, 2, 4.0); a(3, 3, 4.0);           // LO clustering
  a(3, 0, 5.0); a(2, 1, 5.0);           // refill after a sweep
  a(4, 4, 4.0); a(5, 5, 4.0);
  a(4, 2, 2.0); a(5, 3, 2.0);           // cancels follow adds
  return p;
}

inline tf::SyntheticConfig default_synth(double horizon_s, std::uint64_t seed) {
  tf::SyntheticConfig c;
  c.flow = default_flow();
  c.horizon_s = horizon_s;
  c.seed = seed;
  return c;
}

}  // namespace tftest
