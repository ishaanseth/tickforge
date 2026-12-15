#include "tickforge/synthetic.hpp"

#include <algorithm>
#include <cmath>
#include <random>
#include <stdexcept>

#include "tickforge/matching_engine.hpp"

namespace tf {
namespace {

Event make(EventType t, Timestamp ts, OrderId id, Side side, Price price, Qty qty, OrderId aux = 0) {
  Event e{};
  e.ts = ts;
  e.id = id;
  e.new_id = aux;
  e.price = price;
  e.qty = qty;
  e.type = static_cast<std::uint8_t>(t);
  e.side = static_cast<std::uint8_t>(side);
  return e;
}

}  // namespace

std::vector<Event> generate_synthetic(const SyntheticConfig& cfg) {
  if (cfg.flow.dim != flow::kDim) throw std::invalid_argument("synthetic flow must be 6-dimensional");
  std::mt19937_64 rng(cfg.seed ^ 0xA5A5A5A5ULL);
  std::uniform_real_distribution<double> unif(0.0, 1.0);
  std::geometric_distribution<int> lo_lots(cfg.lo_size_geom_p);
  std::geometric_distribution<int> mo_lots(cfg.mo_size_geom_p);
  std::geometric_distribution<int> depth(cfg.depth_geom_p);

  MatchingEngine eng(1 << 16);
  OrderBook& book = eng.book();
  std::vector<Event> out;
  std::vector<Fill> fills;
  OrderId next_id = 1;
  std::uint64_t match_no = 1;

  // Seed the book just before the start.
  const Timestamp t0 = cfg.start_ns - 1'000'000;
  const Price bid0 = cfg.start_mid - cfg.tick;
  const Price ask0 = bid0 + cfg.tick;
  for (int l = 0; l < cfg.init_levels; ++l) {
    for (Side s : {Side::Buy, Side::Sell}) {
      const Price px = s == Side::Buy ? bid0 - l * cfg.tick : ask0 + l * cfg.tick;
      const OrderId id = next_id++;
      book.add(id, s, px, cfg.init_level_qty);
      out.push_back(make(EventType::Add, t0, id, s, px, cfg.init_level_qty));
    }
  }

  auto reference_price = [&](Side s) -> Price {
    if (auto b = book.best(s)) return *b;
    // Empty side: anchor on the other side.
    if (auto o = book.best(opposite(s))) return s == Side::Buy ? *o - cfg.tick : *o + cfg.tick;
    return s == Side::Buy ? bid0 : ask0;
  };

  // Keep both sides alive so the simulation never degenerates: a side emptied
  // by a sweep or a cancel is refilled one tick away from the other side.
  auto ensure_side = [&](Side s, Timestamp ts) {
    if (book.best(s)) return;
    const Price px = reference_price(s);
    const OrderId id = next_id++;
    book.add(id, s, px, cfg.init_level_qty);
    out.push_back(make(EventType::Add, ts, id, s, px, cfg.init_level_qty));
  };

  const hawkes::Sample sample = hawkes::simulate(cfg.flow, cfg.horizon_s, cfg.seed);
  Timestamp last_ts = cfg.start_ns;
  for (std::size_t k = 0; k < sample.times.size(); ++k) {
    Timestamp ts = cfg.start_ns + static_cast<Timestamp>(std::llround(sample.times[k] * 1e9));
    ts = std::max(ts, last_ts + 1);  // strictly increasing, like ITCH ns stamps within one stock
    last_ts = ts;
    const int m = sample.marks[k];
    if (m == flow::kMarketBuy || m == flow::kMarketSell) {
      const Side side = m == flow::kMarketBuy ? Side::Buy : Side::Sell;
      const Qty qty = cfg.lot * (1 + mo_lots(rng));
      fills.clear();
      eng.submit_market(next_id++, side, qty, fills);
      for (const Fill& f : fills) {
        out.push_back(make(EventType::Execute, ts, f.maker, opposite(side), 0, f.qty, match_no++));
      }
      ensure_side(opposite(side), ts);
    } else if (m == flow::kLimitBid || m == flow::kLimitAsk) {
      const Side side = m == flow::kLimitBid ? Side::Buy : Side::Sell;
      const Price best = reference_price(side);
      const auto contra = book.best(opposite(side));
      Price px = 0;
      const bool wide = contra && std::llabs(*contra - best) > cfg.tick;
      if (wide && unif(rng) < cfg.p_improve) {
        px = side == Side::Buy ? best + cfg.tick : best - cfg.tick;
      } else {
        const int d = depth(rng);
        px = side == Side::Buy ? best - d * cfg.tick : best + d * cfg.tick;
      }
      if (px <= 0) continue;
      if (contra && (side == Side::Buy ? px >= *contra : px <= *contra)) continue;  // stay passive
      const Qty qty = cfg.lot * (1 + lo_lots(rng));
      const OrderId id = next_id++;
      book.add(id, side, px, qty);
      out.push_back(make(EventType::Add, ts, id, side, px, qty));
    } else {
      const Side side = m == flow::kCancelBid ? Side::Buy : Side::Sell;
      // Pick a resting order uniformly among those within the cancel window.
      const auto levels = book.depth(side, static_cast<std::size_t>(cfg.cancel_window_levels));
      if (levels.empty()) continue;
      const Price limit = levels.back().price;
      std::vector<std::pair<OrderId, Qty>> cands;
      book.for_each(side, [&](const Order& o) {
        const bool inside = side == Side::Buy ? o.price >= limit : o.price <= limit;
        if (inside) cands.emplace_back(o.id, o.qty);
      });
      if (cands.empty()) continue;
      std::uniform_int_distribution<std::size_t> pick(0, cands.size() - 1);
      const auto [id, qty] = cands[pick(rng)];
      if (qty > cfg.lot && unif(rng) < cfg.partial_cancel_p) {
        const Qty part = cfg.lot;
        book.cancel(id, part);
        out.push_back(make(EventType::Cancel, ts, id, side, 0, part));
      } else {
        book.remove(id);
        out.push_back(make(EventType::Delete, ts, id, side, 0, 0));
      }
      ensure_side(side, ts);
    }
  }
  return out;
}

}  // namespace tf
