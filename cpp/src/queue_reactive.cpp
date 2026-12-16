#include "tickforge/queue_reactive.hpp"

#include <algorithm>
#include <cmath>
#include <random>
#include <stdexcept>

namespace tf::qr {

bool Model::valid() const {
  if (bins < 1 || !(bin_shares > 0.0) || !(tick > 0.0) || !(theta >= 0.0 && theta <= 1.0)) return false;
  const auto b = static_cast<std::size_t>(bins);
  if (rates.size() != 3 * b || size_offset.size() != 3 * b + 1 || reinit.empty()) return false;
  if (size_offset.front() != 0 || size_offset.back() != static_cast<std::int64_t>(sizes.size())) return false;
  for (std::size_t i = 0; i + 1 < size_offset.size(); ++i) {
    if (size_offset[i + 1] < size_offset[i]) return false;
  }
  for (double r : rates) {
    if (!(r >= 0.0) || !std::isfinite(r)) return false;
  }
  // A positive rate needs sizes to draw from.
  for (std::size_t i = 0; i < 3 * b; ++i) {
    if (rates[i] > 0.0 && size_offset[i + 1] == size_offset[i]) return false;
  }
  for (std::int64_t s : sizes) {
    if (s <= 0) return false;
  }
  for (std::int64_t s : reinit) {
    if (s <= 0) return false;
  }
  if (reinit_new.empty() != reinit_old.empty()) return false;
  for (const auto* pool : {&reinit_new, &reinit_old}) {
    for (std::int64_t s : *pool) {
      if (s <= 0) return false;
    }
  }
  return true;
}

int Model::bin(std::int64_t q) const {
  const auto b = static_cast<int>(std::floor(static_cast<double>(q) / bin_shares));
  return std::clamp(b, 0, bins - 1);
}

Path simulate(const Model& m, double mid0, double T, double step, std::uint64_t seed) {
  if (!m.valid()) throw std::invalid_argument("invalid queue-reactive model");
  if (!(T > 0.0) || !(step > 0.0)) throw std::invalid_argument("T and step must be positive");
  std::mt19937_64 rng(seed);
  std::uniform_real_distribution<double> unif(0.0, 1.0);
  const auto B = static_cast<std::size_t>(m.bins);
  auto draw = [&](std::size_t lo, std::size_t hi, const std::vector<std::int64_t>& pool) {
    const auto span = hi - lo;
    const auto k = std::min<std::size_t>(span - 1, static_cast<std::size_t>(unif(rng) * static_cast<double>(span)));
    return pool[lo + k];
  };
  auto draw_reinit = [&]() { return draw(0, m.reinit.size(), m.reinit); };

  Path out;
  const auto n_grid = static_cast<std::size_t>(std::floor(T / step)) + 1;
  out.grid_mid.reserve(n_grid);
  out.grid_bid_q.reserve(n_grid);
  out.grid_ask_q.reserve(n_grid);
  std::int64_t q[2] = {draw_reinit(), draw_reinit()};  // 0 = bid, 1 = ask
  double mid = mid0;
  double t = 0.0;
  double next_grid = 0.0;
  double lam[6];
  while (true) {
    double total = 0.0;
    for (int s = 0; s < 2; ++s) {
      const auto b = static_cast<std::size_t>(m.bin(q[s]));
      for (int ty = 0; ty < 3; ++ty) {
        lam[s * 3 + ty] = m.rates[static_cast<std::size_t>(ty) * B + b];
        total += lam[s * 3 + ty];
      }
    }
    if (!(total > 0.0)) throw std::runtime_error("queue-reactive model has an absorbing state");
    const double t_new = t - std::log(1.0 - unif(rng)) / total;
    while (next_grid <= std::min(t_new, T) && out.grid_mid.size() < n_grid) {
      out.grid_mid.push_back(mid);
      out.grid_bid_q.push_back(q[0]);
      out.grid_ask_q.push_back(q[1]);
      next_grid += step;
    }
    if (t_new > T) break;
    t = t_new;
    double u = unif(rng) * total;
    int pick = 5;
    for (int i = 0; i < 6; ++i) {
      if (u < lam[i]) {
        pick = i;
        break;
      }
      u -= lam[i];
    }
    const int s = pick / 3;
    const int ty = pick % 3;
    const auto idx = static_cast<std::size_t>(ty) * B + static_cast<std::size_t>(m.bin(q[s]));
    const std::int64_t size = draw(static_cast<std::size_t>(m.size_offset[idx]),
                                   static_cast<std::size_t>(m.size_offset[idx + 1]), m.sizes);
    ++out.events;
    ++out.counts[ty];
    if (ty == kLimit) {
      q[s] += size;
      continue;
    }
    q[s] -= std::min(size, q[s]);
    if (q[s] > 0) continue;
    if (unif(rng) < m.theta) {
      const double dir = s == 0 ? -1.0 : 1.0;  // bid emptied => price falls
      mid += dir * m.tick;
      out.change_times.push_back(t);
      out.change_sign.push_back(static_cast<std::int8_t>(dir));
      if (m.reinit_new.empty()) {
        q[0] = draw_reinit();
        q[1] = draw_reinit();
      } else {
        // Bid emptied: the price falls, the new ask forms at the old bid price.
        const int fresh = s == 0 ? 1 : 0;
        q[fresh] = draw(0, m.reinit_new.size(), m.reinit_new);
        q[1 - fresh] = draw(0, m.reinit_old.size(), m.reinit_old);
      }
    } else {
      q[s] = draw_reinit();
    }
  }
  while (out.grid_mid.size() < n_grid) {
    out.grid_mid.push_back(mid);
    out.grid_bid_q.push_back(q[0]);
    out.grid_ask_q.push_back(q[1]);
  }
  return out;
}

}  // namespace tf::qr
