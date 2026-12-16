#include "tickforge/backtest.hpp"

#include <algorithm>
#include <cmath>
#include <optional>
#include <stdexcept>

#include "tickforge/quoting.hpp"
#include "tickforge/replay.hpp"

namespace tf {
namespace {

struct VirtualOrder {
  bool live = false;
  Price price = 0;
  Qty qty = 0;
  Qty ahead = 0;
  std::uint64_t seq_bound = 0;  // real orders with seq < bound are ahead of us
};

struct Pending {
  bool active = false;
  Timestamp effective = 0;
  Price price = 0;  // 0 => cancel only
  Qty qty = 0;
};

constexpr double kScale = static_cast<double>(kPriceScale);

}  // namespace

BacktestResult run_backtest(const Event* events, std::size_t n, const BacktestConfig& cfg) {
  if (cfg.policy == Policy::MicroPrice &&
      (cfg.imb_bins < 1 || cfg.spread_states < 1 ||
       cfg.fair_adj.size() != static_cast<std::size_t>(cfg.imb_bins) * static_cast<std::size_t>(cfg.spread_states))) {
    throw std::invalid_argument("MicroPrice policy needs a fair_adj table of spread_states x imb_bins");
  }
  BacktestResult res;
  Replayer rep(reserve_for(n));
  std::vector<TapeRow> rows;
  rows.reserve(4);

  VirtualOrder vo[2];  // index by Side
  Pending pend[2];
  std::int64_t inventory = 0;
  double cash = 0.0;
  double var = cfg.sigma_init * cfg.sigma_init;
  std::optional<double> last_mid;
  Timestamp last_mid_ts = 0;
  Timestamp next_decision = cfg.start_ns;
  double fill_mid = 0.0;  // mid just before the event being processed

  auto mid_now = [&]() -> std::optional<double> {
    const auto bb = rep.book().best_bid();
    const auto ba = rep.book().best_ask();
    if (!bb || !ba || *bb >= *ba) return std::nullopt;
    return (static_cast<double>(*bb) + static_cast<double>(*ba)) / 2.0 / kScale;
  };

  auto fill = [&](Side s, Qty q, Timestamp ts) {
    VirtualOrder& o = vo[static_cast<int>(s)];
    q = std::min(q, o.qty);
    if (q <= 0) return;
    const double px = static_cast<double>(o.price) / kScale;
    const double m = fill_mid > 0.0 ? fill_mid : px;
    if (s == Side::Buy) {
      inventory += q;
      cash -= px * static_cast<double>(q);
    } else {
      inventory -= q;
      cash += px * static_cast<double>(q);
    }
    const double rebate = cfg.maker_rebate * static_cast<double>(q);
    cash += rebate;
    res.rebates += rebate;
    res.volume += q;
    res.fills.push_back(FillRecord{ts, o.price, q, inventory, m, static_cast<std::uint8_t>(s), {}});
    o.qty -= q;
    if (o.qty == 0) o.live = false;
  };

  auto activate_due = [&](Timestamp now) {
    for (int si = 0; si < 2; ++si) {
      Pending& p = pend[si];
      if (!p.active || p.effective > now) continue;
      p.active = false;
      VirtualOrder& o = vo[si];
      o.live = false;
      if (p.price <= 0) continue;
      const Side s = static_cast<Side>(si);
      Price px = p.price;
      // Post-only: never cross the real contra best at arrival.
      if (auto contra = rep.book().best(opposite(s))) {
        if (s == Side::Buy && px >= *contra) px = *contra - cfg.tick;
        if (s == Side::Sell && px <= *contra) px = *contra + cfg.tick;
      }
      if (px <= 0) continue;
      o.live = true;
      o.price = px;
      o.qty = p.qty;
      o.ahead = rep.book().level_qty(s, px);
      o.seq_bound = rep.book().next_seq();
    }
  };

  auto decide = [&](Timestamp t) {
    const auto mid = mid_now();
    if (!mid) return;
    if (last_mid) {
      const double dt = static_cast<double>(t - last_mid_ts) / 1e9;
      if (dt > 0) {
        const double d = *mid - *last_mid;
        const double lam = std::exp(-dt * std::log(2.0) / cfg.sigma_halflife_s);
        var = lam * var + (1.0 - lam) * (d * d / dt);
      }
    }
    last_mid = mid;
    last_mid_ts = t;
    const double sigma = std::sqrt(var);
    const double q = static_cast<double>(inventory) / static_cast<double>(cfg.order_size);
    quoting::Offsets off{};
    switch (cfg.policy) {
      case Policy::Symmetric: off = quoting::symmetric(cfg.half_spread); break;
      case Policy::AvellanedaStoikov: {
        const double tau = std::max(0.0, static_cast<double>(cfg.end_ns - t) / 1e9);
        off = quoting::avellaneda_stoikov(q, sigma, cfg.gamma, cfg.k, tau);
        break;
      }
      case Policy::GLFT: off = quoting::glft_asymptotic(q, sigma, cfg.gamma, cfg.k, cfg.A); break;
      case Policy::MicroPrice: off = quoting::glft_asymptotic(q, sigma, cfg.gamma, cfg.k, cfg.A); break;
    }
    double center = *mid;
    bool pull_bid = false;
    bool pull_ask = false;
    if (cfg.policy == Policy::MicroPrice) {
      const Price bb0 = *rep.book().best_bid();
      const Price ba0 = *rep.book().best_ask();
      const double qb = static_cast<double>(rep.book().level_qty(Side::Buy, bb0));
      const double qa = static_cast<double>(rep.book().level_qty(Side::Sell, ba0));
      const double imb = qb + qa > 0.0 ? qb / (qb + qa) : 0.5;
      const int b = std::clamp(static_cast<int>(imb * cfg.imb_bins), 0, cfg.imb_bins - 1);
      const auto spread_ticks = static_cast<int>((ba0 - bb0 + cfg.tick / 2) / cfg.tick);
      const int srow = std::clamp(spread_ticks, 1, cfg.spread_states) - 1;
      const double adj = cfg.fair_adj[static_cast<std::size_t>(srow * cfg.imb_bins + b)];
      center += adj;
      if (cfg.adverse_threshold > 0.0) {
        pull_ask = adj >= cfg.adverse_threshold;
        pull_bid = adj <= -cfg.adverse_threshold;
      }
    }
    const double tick = static_cast<double>(cfg.tick);
    // Round away from mid onto the tick grid; the epsilon stops 99.99 * 1e4 / 100
    // landing on 9998.999... and being floored a whole tick too far.
    Price bid = static_cast<Price>(std::floor((center - off.bid) * kScale / tick + 1e-9)) * cfg.tick;
    Price ask = static_cast<Price>(std::ceil((center + off.ask) * kScale / tick - 1e-9)) * cfg.tick;
    const Price bb = *rep.book().best_bid();
    const Price ba = *rep.book().best_ask();
    bid = std::min(bid, ba - cfg.tick);
    ask = std::max(ask, bb + cfg.tick);
    if (q >= cfg.max_inventory_lots || pull_bid) bid = 0;
    if (q <= -cfg.max_inventory_lots || pull_ask) ask = 0;
    const Price want[2] = {bid, ask};
    for (int si = 0; si < 2; ++si) {
      const VirtualOrder& o = vo[si];
      const Pending& p = pend[si];
      const Price current = p.active ? p.price : (o.live ? o.price : 0);
      if (current == want[si]) continue;  // keep queue position
      if (want[si] <= 0 && !o.live && !p.active) continue;
      pend[si] = Pending{true, t + cfg.latency_ns, std::max<Price>(want[si], 0), cfg.order_size};
    }
    res.marks.push_back(MarkRecord{t, *mid, sigma, cash, inventory, std::max<Price>(bid, 0),
                                   std::max<Price>(ask, 0)});
  };

  auto on_row = [&](const TapeRow& r) {
    const auto type = static_cast<EventType>(r.type);
    const bool regular = (r.flags & tape_flags::kRegular) != 0;
    if (!regular || (r.flags & tape_flags::kUnknownRef)) return;
    for (int si = 0; si < 2; ++si) {
      VirtualOrder& o = vo[si];
      if (!o.live) continue;
      const Side s = static_cast<Side>(si);
      const bool same_side = r.side == static_cast<std::uint8_t>(s);
      const bool better_or_equal_for_aggressor =
          s == Side::Buy ? r.price <= o.price : r.price >= o.price;
      switch (type) {
        case EventType::Execute: {
          if (!same_side) break;
          if (r.price == o.price) {
            if (r.seq < o.seq_bound) {
              o.ahead = std::max<Qty>(0, o.ahead - r.qty);
            } else {
              o.ahead = 0;
              fill(s, r.qty, r.ts);
            }
          } else if (better_or_equal_for_aggressor) {
            // A worse-priced resting order traded: our level was swept.
            fill(s, o.qty, r.ts);
          }
          break;
        }
        case EventType::Cancel:
        case EventType::Delete: {
          if (same_side && r.price == o.price && r.seq < o.seq_bound) {
            o.ahead = std::max<Qty>(0, o.ahead - r.qty);
          }
          break;
        }
        case EventType::Replace: {
          if ((r.flags & tape_flags::kReplaceOut) && same_side && r.price == o.price && r.seq < o.seq_bound) {
            o.ahead = std::max<Qty>(0, o.ahead - r.qty);
          }
          if ((r.flags & tape_flags::kReplaceIn) && !same_side && better_or_equal_for_aggressor) {
            fill(s, r.qty, r.ts);
          }
          break;
        }
        case EventType::Add: {
          // A contra order priced through our quote rested: it would have hit us.
          if (!same_side && better_or_equal_for_aggressor) fill(s, r.qty, r.ts);
          break;
        }
        default: break;
      }
    }
  };

  for (std::size_t i = 0; i < n; ++i) {
    const Event& e = events[i];
    if (e.ts >= cfg.end_ns) break;
    while (next_decision <= e.ts && next_decision < cfg.end_ns) {
      activate_due(next_decision);
      decide(next_decision);
      next_decision += cfg.requote_ns;
    }
    activate_due(e.ts);
    fill_mid = mid_now().value_or(0.0);
    rows.clear();
    rep.apply(e, &rows);
    if (e.ts >= cfg.start_ns) {
      for (const TapeRow& r : rows) on_row(r);
    }
  }

  res.final_inventory = inventory;
  res.final_mid = mid_now().value_or(last_mid.value_or(0.0));
  if (cfg.liquidate_at_end && inventory != 0) {
    // Cross the spread, walking real depth, and pay the taker fee.
    const Side contra = inventory > 0 ? Side::Buy : Side::Sell;
    Qty left = std::llabs(inventory);
    double proceeds = 0.0;
    for (const LevelView& l : rep.book().depth(contra, 1000)) {
      const Qty q = std::min(left, l.qty);
      proceeds += static_cast<double>(q) * static_cast<double>(l.price) / kScale;
      left -= q;
      if (left == 0) break;
    }
    const double filled = static_cast<double>(std::llabs(inventory) - left);
    const double fee = cfg.taker_fee * filled;
    res.fees += fee;
    if (inventory > 0) {
      cash += proceeds - fee;
      res.liquidation_cost = filled * res.final_mid - proceeds + fee;
    } else {
      cash -= proceeds + fee;
      res.liquidation_cost = proceeds - filled * res.final_mid + fee;
    }
    inventory = inventory > 0 ? left : -left;
  }
  res.cash = cash;
  res.pnl = cash + static_cast<double>(inventory) * res.final_mid;
  return res;
}

}  // namespace tf
