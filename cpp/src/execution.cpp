#include "tickforge/execution.hpp"

#include <algorithm>

#include "tickforge/replay.hpp"

namespace tf {

std::vector<SliceFill> run_schedule(const Event* events, std::size_t n, Side side, const Timestamp* times,
                                    const std::int64_t* qty, std::size_t m) {
  Replayer rep(reserve_for(n));
  std::vector<SliceFill> out;
  out.reserve(m);
  std::size_t i = 0;
  const Side contra = opposite(side);
  constexpr double kScale = static_cast<double>(kPriceScale);
  for (std::size_t s = 0; s < m; ++s) {
    while (i < n && events[i].ts < times[s]) rep.apply(events[i++]);
    SliceFill f{};
    f.ts = times[s];
    f.requested = qty[s];
    const auto bb = rep.book().best_bid();
    const auto ba = rep.book().best_ask();
    if (bb && ba) f.mid = (static_cast<double>(*bb) + static_cast<double>(*ba)) / 2.0 / kScale;
    const auto best = rep.book().best(contra);
    f.best = best ? static_cast<double>(*best) / kScale : 0.0;
    Qty left = qty[s];
    double notional = 0.0;
    for (const LevelView& l : rep.book().depth(contra, 10'000)) {
      if (left <= 0) break;
      const Qty q = std::min(left, l.qty);
      notional += static_cast<double>(q) * static_cast<double>(l.price) / kScale;
      left -= q;
      ++f.levels;
    }
    f.filled = qty[s] - left;
    f.avg_price = f.filled > 0 ? notional / static_cast<double>(f.filled) : 0.0;
    out.push_back(f);
  }
  return out;
}

std::vector<std::int64_t> book_snapshots(const Event* events, std::size_t n, const Timestamp* grid,
                                         std::size_t m, std::size_t levels) {
  Replayer rep(reserve_for(n));
  std::vector<std::int64_t> out(m * levels * 4, 0);
  std::size_t i = 0;
  for (std::size_t g = 0; g < m; ++g) {
    while (i < n && events[i].ts < grid[g]) rep.apply(events[i++]);
    std::int64_t* row = out.data() + g * levels * 4;
    const auto bids = rep.book().depth(Side::Buy, levels);
    const auto asks = rep.book().depth(Side::Sell, levels);
    for (std::size_t l = 0; l < bids.size(); ++l) {
      row[l] = bids[l].price;
      row[levels + l] = bids[l].qty;
    }
    for (std::size_t l = 0; l < asks.size(); ++l) {
      row[2 * levels + l] = asks[l].price;
      row[3 * levels + l] = asks[l].qty;
    }
  }
  return out;
}

}  // namespace tf
