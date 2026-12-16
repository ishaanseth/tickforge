#include "tickforge/queue_maker.hpp"

#include <algorithm>
#include <cmath>
#include <deque>
#include <limits>
#include <optional>
#include <stdexcept>

#include "tickforge/replay.hpp"

namespace tf {
namespace {

constexpr double kScale = static_cast<double>(kPriceScale);
constexpr double kNaN = std::numeric_limits<double>::quiet_NaN();

struct Ord {
  Price price = 0;
  Qty qty = 0;
  Qty ahead = 0;
  Qty ahead0 = 0;
  std::uint64_t seq_bound = 0;  // real orders with seq < bound are ahead of us
  Timestamp cancel_at = -1;     // >= 0 once a cancel is in flight
  bool touch = false;
};

struct Place {
  Timestamp at = 0;
  Price price = 0;
  Qty qty = 0;
  bool touch = false;
};

struct Markout {
  std::size_t fill = 0;
  Timestamp t1 = 0;
  Timestamp t10 = 0;
  bool done1 = false;
};

}  // namespace

QueueMakerResult run_queue_maker(const Event* events, std::size_t n, const QueueMakerConfig& cfg) {
  if (cfg.levels < 1 || cfg.order_size <= 0 || cfg.max_inventory_lots < 1 || cfg.tick <= 0) {
    throw std::invalid_argument("queue maker needs levels >= 1, order_size > 0, max_inventory_lots >= 1");
  }
  QueueMakerResult res;
  Replayer rep(reserve_for(n));
  std::vector<TapeRow> rows;
  rows.reserve(8);

  std::vector<Ord> live[2];
  std::vector<Place> pending[2];
  std::deque<Markout> markouts;
  std::int64_t inventory = 0;
  double cash = 0.0;
  double fill_mid = 0.0;
  Timestamp next_mark = cfg.start_ns;
  const Qty cap = static_cast<Qty>(cfg.max_inventory_lots) * cfg.order_size;

  auto mid_now = [&]() -> std::optional<double> {
    const auto bb = rep.book().best_bid();
    const auto ba = rep.book().best_ask();
    if (!bb || !ba || *bb >= *ba) return std::nullopt;
    return (static_cast<double>(*bb) + static_cast<double>(*ba)) / 2.0 / kScale;
  };

  auto sell_fees = [&](double px, double q) { return cfg.sec_fee_rate * px * q + cfg.taf_per_share * q; };

  auto fill = [&](Side s, Ord& o, Qty q, Timestamp ts, std::uint8_t source) {
    q = std::min(q, o.qty);
    if (q <= 0) return;
    const double px = static_cast<double>(o.price) / kScale;
    const double dq = static_cast<double>(q);
    if (s == Side::Buy) {
      inventory += q;
      cash -= px * dq;
    } else {
      inventory -= q;
      const double f = sell_fees(px, dq);
      cash += px * dq - f;
      res.fees += f;
    }
    const double rebate = cfg.maker_rebate * dq;
    cash += rebate;
    res.rebates += rebate;
    res.volume += q;
    res.fills.push_back(QMFill{ts, o.price, q, inventory, fill_mid > 0.0 ? fill_mid : px, kNaN, kNaN,
                               static_cast<double>(o.ahead0), static_cast<std::uint8_t>(s),
                               static_cast<std::uint8_t>(o.touch), source, {}});
    markouts.push_back(Markout{res.fills.size() - 1, ts + 1'000'000'000, ts + 10'000'000'000, false});
    o.qty -= q;
  };

  auto prune = [&]() {
    for (auto& side : live) {
      side.erase(std::remove_if(side.begin(), side.end(), [](const Ord& o) { return o.qty <= 0; }), side.end());
    }
  };

  auto activate_due = [&](Timestamp now) {
    for (int si = 0; si < 2; ++si) {
      const Side s = static_cast<Side>(si);
      auto& lv = live[si];
      lv.erase(std::remove_if(lv.begin(), lv.end(),
                              [&](const Ord& o) { return o.cancel_at >= 0 && o.cancel_at <= now; }),
               lv.end());
      auto& pd = pending[si];
      std::size_t keep = 0;
      for (std::size_t i = 0; i < pd.size(); ++i) {
        const Place& p = pd[i];
        if (p.at > now) {
          pd[keep++] = p;
          continue;
        }
        // Post-only: an order that would cross the real contra best is rejected.
        if (auto contra = rep.book().best(opposite(s))) {
          if ((s == Side::Buy && p.price >= *contra) || (s == Side::Sell && p.price <= *contra)) continue;
        }
        const Qty ahead = rep.book().level_qty(s, p.price);
        lv.push_back(Ord{p.price, p.qty, ahead, ahead, rep.book().next_seq(), -1, p.touch});
      }
      pd.resize(keep);
    }
  };

  auto on_row = [&](const TapeRow& r) {
    const auto type = static_cast<EventType>(r.type);
    const bool regular = (r.flags & tape_flags::kRegular) != 0;
    if (!regular || (r.flags & tape_flags::kUnknownRef)) return;
    for (int si = 0; si < 2; ++si) {
      const Side s = static_cast<Side>(si);
      for (Ord& o : live[si]) {
        if (o.qty <= 0) continue;
        const bool same_side = r.side == static_cast<std::uint8_t>(s);
        const bool through = s == Side::Buy ? r.price <= o.price : r.price >= o.price;
        switch (type) {
          case EventType::Execute:
          case EventType::ExecutePrice: {
            if (!same_side) break;
            if (r.price == o.price) {
              if (r.seq < o.seq_bound) {
                o.ahead = std::max<Qty>(0, o.ahead - r.qty);
              } else {
                o.ahead = 0;
                fill(s, o, r.qty, r.ts, 0);
              }
            } else if (through) {
              fill(s, o, o.qty, r.ts, 1);  // a worse-priced order traded: our level was swept
            }
            break;
          }
          case EventType::Cancel:
          case EventType::Delete:
            if (same_side && r.price == o.price && r.seq < o.seq_bound) o.ahead = std::max<Qty>(0, o.ahead - r.qty);
            break;
          case EventType::Replace:
            if ((r.flags & tape_flags::kReplaceOut) && same_side && r.price == o.price && r.seq < o.seq_bound) {
              o.ahead = std::max<Qty>(0, o.ahead - r.qty);
            }
            if ((r.flags & tape_flags::kReplaceIn) && !same_side && through) fill(s, o, r.qty, r.ts, 2);
            break;
          case EventType::Add:
            if (!same_side && through) fill(s, o, r.qty, r.ts, 2);  // a contra order priced through us rested
            break;
          case EventType::HiddenTrade:
            // A hidden print strictly through our price means our better-priced order would
            // have traded first. A print *at* our price does not: on these data the displayed
            // queue is still there after every such print, so it says nothing about us.
            if (r.price % cfg.tick == 0 && through && r.price != o.price) fill(s, o, r.qty, r.ts, 3);
            break;
          default: break;
        }
      }
    }
    prune();
  };

  auto decide = [&](Timestamp t) {
    const auto bbo = rep.book().best_bid();
    const auto bao = rep.book().best_ask();
    if (!bbo || !bao || *bbo >= *bao) return;
    const Price bb = *bbo;
    const Price ba = *bao;
    const double qb = static_cast<double>(rep.book().level_qty(Side::Buy, bb));
    const double qa = static_cast<double>(rep.book().level_qty(Side::Sell, ba));
    const double imb = qb + qa > 0.0 ? qb / (qb + qa) : 0.5;
    const auto spread_ticks = (ba - bb + cfg.tick / 2) / cfg.tick;
    const double lots = static_cast<double>(inventory) / static_cast<double>(cfg.order_size);
    for (int si = 0; si < 2; ++si) {
      const Side s = static_cast<Side>(si);
      const bool buy = s == Side::Buy;
      const double share = buy ? imb : 1.0 - imb;
      const double skew = cfg.inv_skew * (buy ? lots : -lots);
      const Price touch = buy ? bb : ba;
      const Price dir = buy ? -cfg.tick : cfg.tick;  // one level deeper
      auto& lv = live[si];
      auto& pd = pending[si];
      Qty exposure = buy ? inventory : -inventory;
      for (Ord& o : lv) {
        exposure += o.qty;
        if (o.cancel_at >= 0) continue;
        const Price k = (o.price - touch) / dir;
        const bool better_than_touch = buy ? o.price > touch : o.price < touch;
        bool cancel = better_than_touch || k >= cfg.levels || (k == 0 && share < cfg.keep_imb + skew);
        if (!cancel && k == 0 && cfg.guard_behind > 0 && o.ahead <= cfg.guard_ahead) {
          const Qty behind = rep.book().level_qty(s, o.price) - o.ahead;
          cancel = behind < cfg.guard_behind;
        }
        if (cancel) {
          o.cancel_at = t + cfg.latency_ns;
          ++res.cancels;
        }
      }
      for (const Place& p : pd) exposure += p.qty;
      for (int k = 0; k < cfg.levels; ++k) {
        const Price px = touch + dir * k;
        if (px <= 0) break;
        if (k == 0 && (spread_ticks > cfg.max_spread_ticks || share < cfg.join_imb + skew ||
                       (cfg.max_join_queue > 0 && rep.book().level_qty(s, px) > cfg.max_join_queue))) {
          continue;
        }
        const bool have = std::any_of(lv.begin(), lv.end(), [&](const Ord& o) { return o.price == px; }) ||
                          std::any_of(pd.begin(), pd.end(), [&](const Place& p) { return p.price == px; });
        if (have) continue;
        if (exposure + cfg.order_size > cap) break;
        pd.push_back(Place{t + cfg.latency_ns, px, cfg.order_size, k == 0});
        exposure += cfg.order_size;
        ++res.orders;
      }
    }
  };

  for (std::size_t i = 0; i < n; ++i) {
    const Event& e = events[i];
    if (e.ts >= cfg.end_ns) break;
    activate_due(e.ts);
    const auto m = mid_now();
    fill_mid = m.value_or(0.0);
    if (m) {
      while (!markouts.empty()) {
        Markout& mo = markouts.front();
        if (!mo.done1) {
          if (mo.t1 >= e.ts) break;
          res.fills[mo.fill].mid_1s = *m;
          mo.done1 = true;
        }
        if (mo.t10 >= e.ts) break;
        res.fills[mo.fill].mid_10s = *m;
        markouts.pop_front();
      }
      while (next_mark < e.ts && next_mark < cfg.end_ns) {
        if (next_mark >= cfg.start_ns) res.marks.push_back(QMMark{next_mark, *m, cash, inventory});
        next_mark += cfg.mark_every_ns;
      }
    }
    rows.clear();
    rep.apply(e, &rows);
    if (e.ts < cfg.start_ns) continue;
    for (const TapeRow& r : rows) on_row(r);
    decide(e.ts);
  }

  // Cancel everything; flatten what is left by walking real depth.
  res.final_inventory = inventory;
  res.final_mid = mid_now().value_or(fill_mid);
  if (cfg.liquidate_at_end && inventory != 0) {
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
    double fee = cfg.taker_fee * filled;
    if (inventory > 0) fee += sell_fees(filled > 0 ? proceeds / filled : 0.0, filled);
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
