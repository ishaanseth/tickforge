#include "tickforge/features.hpp"

#include <limits>

#include "tickforge/order_book.hpp"
#include "tickforge/replay.hpp"

namespace tf {
namespace {

constexpr Price kNoAsk = std::numeric_limits<Price>::max();

void snapshot(const OrderBook& book, Side side, std::vector<LevelView>& out) {
  const std::size_t k = book.depth_into(side, out.data(), out.size());
  const Price empty = side == Side::Buy ? 0 : kNoAsk;
  for (std::size_t l = k; l < out.size(); ++l) out[l] = LevelView{empty, 0, 0};
}

}  // namespace

GridFeatures grid_features(const Event* events, std::size_t n, const Timestamp* grid, std::size_t m,
                           std::size_t levels) {
  GridFeatures f;
  f.rows = m;
  f.levels = levels;
  f.book.assign(m * levels * 4, 0);
  f.ofi.assign(m * levels, 0.0);
  f.buy_volume.assign(m, 0);
  f.sell_volume.assign(m, 0);
  f.buy_trades.assign(m, 0);
  f.sell_trades.assign(m, 0);
  f.events.assign(m, 0);
  if (levels == 0) return f;

  Replayer rep(reserve_for(n));
  std::vector<LevelView> pb(levels), pa(levels), cb(levels), ca(levels);
  snapshot(rep.book(), Side::Buy, pb);
  snapshot(rep.book(), Side::Sell, pa);
  std::vector<TapeRow> rows;
  rows.reserve(4);

  std::size_t i = 0;
  for (std::size_t g = 0; g < m; ++g) {
    double* ofi = f.ofi.data() + g * levels;
    while (i < n && events[i].ts < grid[g]) {
      const Event& e = events[i++];
      rows.clear();
      rep.apply(e, &rows);
      const auto type = static_cast<EventType>(e.type);
      switch (type) {
        case EventType::Add:
        case EventType::Execute:
        case EventType::ExecutePrice:
        case EventType::Cancel:
        case EventType::Delete:
        case EventType::Replace: ++f.events[g]; break;
        default: break;
      }
      for (const TapeRow& r : rows) {
        const auto rt = static_cast<EventType>(r.type);
        if (rt != EventType::Execute && rt != EventType::ExecutePrice && rt != EventType::HiddenTrade) continue;
        if (r.qty <= 0) continue;
        // The resting order's side is recorded; the aggressor is the other side.
        if (r.side == static_cast<std::uint8_t>(Side::Sell)) {
          f.buy_volume[g] += r.qty;
          ++f.buy_trades[g];
        } else {
          f.sell_volume[g] += r.qty;
          ++f.sell_trades[g];
        }
      }
      if (type == EventType::HiddenTrade || type == EventType::CrossTrade || type == EventType::TradingAction) {
        continue;  // the visible book did not change
      }
      snapshot(rep.book(), Side::Buy, cb);
      snapshot(rep.book(), Side::Sell, ca);
      for (std::size_t l = 0; l < levels; ++l) {
        double el = 0.0;
        if (cb[l].price >= pb[l].price) el += static_cast<double>(cb[l].qty);
        if (cb[l].price <= pb[l].price) el -= static_cast<double>(pb[l].qty);
        if (ca[l].price <= pa[l].price) el -= static_cast<double>(ca[l].qty);
        if (ca[l].price >= pa[l].price) el += static_cast<double>(pa[l].qty);
        ofi[l] += el;
      }
      pb.swap(cb);
      pa.swap(ca);
    }
    std::int64_t* row = f.book.data() + g * levels * 4;
    for (std::size_t l = 0; l < levels; ++l) {
      row[l] = pb[l].price;
      row[levels + l] = pb[l].qty;
      row[2 * levels + l] = pa[l].price == kNoAsk ? 0 : pa[l].price;
      row[3 * levels + l] = pa[l].qty;
    }
  }
  return f;
}

}  // namespace tf
