// pybind11 bindings. Record arrays cross the boundary as raw uint8 buffers
// that the Python layer views with matching numpy structured dtypes
// (tickforge/_dtypes.py), so no per-element conversion happens.
#include <pybind11/numpy.h>
#include <pybind11/pybind11.h>
#include <pybind11/stl.h>

#include <cmath>
#include <cstring>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>

#include "tickforge/backtest.hpp"
#include "tickforge/queue_maker.hpp"
#include "tickforge/event_io.hpp"
#include "tickforge/execution.hpp"
#include "tickforge/features.hpp"
#include "tickforge/hawkes.hpp"
#include "tickforge/hawkes_sumexp.hpp"
#include "tickforge/itch.hpp"
#include "tickforge/matching_engine.hpp"
#include "tickforge/queue_reactive.hpp"
#include "tickforge/quoting.hpp"
#include "tickforge/replay.hpp"
#include "tickforge/synthetic.hpp"

namespace py = pybind11;
using namespace pybind11::literals;

namespace {

template <class T>
py::array_t<std::uint8_t> to_bytes(const std::vector<T>& v) {
  py::array_t<std::uint8_t> out(static_cast<py::ssize_t>(v.size() * sizeof(T)));
  if (!v.empty()) std::memcpy(out.mutable_data(), v.data(), v.size() * sizeof(T));
  return out;
}

template <class T>
std::pair<const T*, std::size_t> view(const py::array& a) {
  if (!(a.flags() & py::array::c_style)) throw std::invalid_argument("array must be C-contiguous");
  const auto bytes = static_cast<std::size_t>(a.nbytes());
  if (bytes % sizeof(T) != 0) throw std::invalid_argument("buffer size is not a multiple of the record size");
  return {static_cast<const T*>(a.data()), bytes / sizeof(T)};
}

tf::hawkes::Params params(const py::array_t<double, py::array::c_style | py::array::forcecast>& mu,
                          const py::array_t<double, py::array::c_style | py::array::forcecast>& alpha,
                          const py::array_t<double, py::array::c_style | py::array::forcecast>& beta) {
  tf::hawkes::Params p;
  p.dim = static_cast<int>(mu.size());
  p.mu.assign(mu.data(), mu.data() + mu.size());
  p.alpha.assign(alpha.data(), alpha.data() + alpha.size());
  p.beta.assign(beta.data(), beta.data() + beta.size());
  if (!p.valid()) throw std::invalid_argument("invalid Hawkes parameters (shapes, positivity)");
  return p;
}

using DArr = py::array_t<double, py::array::c_style | py::array::forcecast>;
using IArr = py::array_t<std::int32_t, py::array::c_style | py::array::forcecast>;
using LArr = py::array_t<std::int64_t, py::array::c_style | py::array::forcecast>;

tf::hawkes::SumExpParams sumexp_params(const DArr& betas, const DArr& mu, const DArr& alpha) {
  tf::hawkes::SumExpParams p;
  p.dim = static_cast<int>(mu.size());
  p.betas.assign(betas.data(), betas.data() + betas.size());
  p.mu.assign(mu.data(), mu.data() + mu.size());
  p.alpha.assign(alpha.data(), alpha.data() + alpha.size());
  if (!p.valid()) throw std::invalid_argument("invalid sum-of-exponentials Hawkes parameters");
  return p;
}

template <class T>
py::array_t<T> vec_array(const std::vector<T>& v) {
  return py::array_t<T>(static_cast<py::ssize_t>(v.size()), v.data());
}

py::dict stats_dict(const tf::ReplayStats& s, bool conserved) {
  py::dict d;
  d["events"] = s.events;
  d["adds"] = s.adds;
  d["executes"] = s.executes;
  d["executes_with_price"] = s.executes_with_price;
  d["cancels"] = s.cancels;
  d["deletes"] = s.deletes;
  d["replaces"] = s.replaces;
  d["hidden_trades"] = s.hidden_trades;
  d["cross_trades"] = s.cross_trades;
  d["unknown_refs"] = s.unknown_refs;
  d["duplicate_adds"] = s.duplicate_adds;
  d["over_executions"] = s.over_executions;
  d["over_cancels"] = s.over_cancels;
  d["regular_executes"] = s.regular_executes;
  d["exec_not_at_best"] = s.exec_not_at_best;
  d["exec_not_at_front"] = s.exec_not_at_front;
  d["crossed_events_regular"] = s.crossed_events_regular;
  d["non_monotonic_ts"] = s.non_monotonic_ts;
  d["shares_added"] = s.shares_added;
  d["shares_executed"] = s.shares_executed;
  d["shares_cancelled"] = s.shares_cancelled;
  d["conserved"] = conserved;
  return d;
}

}  // namespace

PYBIND11_MODULE(_core, m) {
  m.doc() = "tickforge C++ core";
  m.attr("PRICE_SCALE") = tf::kPriceScale;
  m.attr("OPEN_NS") = tf::kOpenNs;
  m.attr("CLOSE_NS") = tf::kCloseNs;
  m.attr("EVENT_SIZE") = sizeof(tf::Event);
  m.attr("TAPE_SIZE") = sizeof(tf::TapeRow);
  m.attr("FILL_SIZE") = sizeof(tf::FillRecord);
  m.attr("MARK_SIZE") = sizeof(tf::MarkRecord);
  m.attr("QM_FILL_SIZE") = sizeof(tf::QMFill);
  m.attr("QM_MARK_SIZE") = sizeof(tf::QMMark);
  m.attr("SLICE_SIZE") = sizeof(tf::SliceFill);

  // ---- data -------------------------------------------------------------
  m.def("read_events", [](const std::string& path) { return to_bytes(tf::read_events(path)); }, "path"_a);
  m.def(
      "write_events",
      [](const std::string& path, const py::array& ev) {
        const auto [p, n] = view<tf::Event>(ev);
        tf::write_events(path, std::vector<tf::Event>(p, p + n));
      },
      "path"_a, "events"_a);
  m.def(
      "parse_itch",
      [](const std::string& path, const std::vector<std::string>& symbols) {
        std::map<std::string, std::vector<tf::Event>> per;
        tf::itch::Stats st;
        {
          py::gil_scoped_release rel;
          st = tf::itch::parse_file(path, symbols,
                                    [&](const std::string& s, const tf::Event& e) { per[s].push_back(e); });
        }
        py::dict out;
        for (const auto& s : symbols) out[py::str(s)] = to_bytes(per[s]);
        py::dict meta;
        meta["messages"] = st.messages;
        meta["bytes"] = st.bytes;
        meta["unknown_types"] = st.unknown_types;
        return py::make_tuple(out, meta);
      },
      "path"_a, "symbols"_a);

  // ---- synthetic market --------------------------------------------------
  m.def(
      "generate_synthetic",
      [](const DArr& mu, const DArr& alpha, const DArr& beta, double horizon_s, std::uint64_t seed,
         double start_mid, int init_levels, std::int64_t init_level_qty, std::int64_t lot, double p_improve,
         double depth_geom_p, double lo_size_geom_p, double mo_size_geom_p, double partial_cancel_p,
         int cancel_window_levels) {
        tf::SyntheticConfig c;
        c.flow = params(mu, alpha, beta);
        c.horizon_s = horizon_s;
        c.seed = seed;
        c.start_mid = static_cast<tf::Price>(std::llround(start_mid * tf::kPriceScale));
        c.init_levels = init_levels;
        c.init_level_qty = init_level_qty;
        c.lot = lot;
        c.p_improve = p_improve;
        c.depth_geom_p = depth_geom_p;
        c.lo_size_geom_p = lo_size_geom_p;
        c.mo_size_geom_p = mo_size_geom_p;
        c.partial_cancel_p = partial_cancel_p;
        c.cancel_window_levels = cancel_window_levels;
        std::vector<tf::Event> ev;
        {
          py::gil_scoped_release rel;
          ev = tf::generate_synthetic(c);
        }
        return to_bytes(ev);
      },
      "mu"_a, "alpha"_a, "beta"_a, "horizon_s"_a = 600.0, "seed"_a = 1, "start_mid"_a = 100.0,
      "init_levels"_a = 10, "init_level_qty"_a = 500, "lot"_a = 100, "p_improve"_a = 0.4,
      "depth_geom_p"_a = 0.55, "lo_size_geom_p"_a = 0.5, "mo_size_geom_p"_a = 0.6, "partial_cancel_p"_a = 0.2,
      "cancel_window_levels"_a = 5);

  // ---- replay ------------------------------------------------------------
  m.def(
      "replay",
      [](const py::array& ev, bool tape) {
        const auto [p, n] = view<tf::Event>(ev);
        tf::Replayer r(tf::reserve_for(n));
        std::vector<tf::TapeRow> rows;
        {
          py::gil_scoped_release rel;
          if (tape) rows.reserve(n + n / 8);
          r.apply_all(p, n, tape ? &rows : nullptr);
        }
        return py::make_tuple(stats_dict(r.stats(), r.conserved()), to_bytes(rows));
      },
      "events"_a, "tape"_a = true);
  m.def(
      "book_snapshots",
      [](const py::array& ev, const LArr& grid, std::size_t levels) {
        const auto [p, n] = view<tf::Event>(ev);
        std::vector<std::int64_t> out;
        {
          py::gil_scoped_release rel;
          out = tf::book_snapshots(p, n, grid.data(), static_cast<std::size_t>(grid.size()), levels);
        }
        py::array_t<std::int64_t> a({grid.size(), static_cast<py::ssize_t>(4 * levels)});
        std::memcpy(a.mutable_data(), out.data(), out.size() * sizeof(std::int64_t));
        return a;
      },
      "events"_a, "grid"_a, "levels"_a = 5);
  m.def(
      "grid_features",
      [](const py::array& ev, const LArr& grid, std::size_t levels) {
        const auto [p, n] = view<tf::Event>(ev);
        tf::GridFeatures f;
        {
          py::gil_scoped_release rel;
          f = tf::grid_features(p, n, grid.data(), static_cast<std::size_t>(grid.size()), levels);
        }
        const auto rows = static_cast<py::ssize_t>(f.rows);
        const auto L = static_cast<py::ssize_t>(levels);
        py::array_t<std::int64_t> book({rows, 4 * L});
        if (!f.book.empty()) std::memcpy(book.mutable_data(), f.book.data(), f.book.size() * sizeof(std::int64_t));
        py::array_t<double> ofi({rows, L});
        if (!f.ofi.empty()) std::memcpy(ofi.mutable_data(), f.ofi.data(), f.ofi.size() * sizeof(double));
        py::dict d;
        d["book"] = book;
        d["ofi"] = ofi;
        d["buy_volume"] = vec_array(f.buy_volume);
        d["sell_volume"] = vec_array(f.sell_volume);
        d["buy_trades"] = vec_array(f.buy_trades);
        d["sell_trades"] = vec_array(f.sell_trades);
        d["events"] = vec_array(f.events);
        return d;
      },
      "events"_a, "grid"_a, "levels"_a = 10);
  m.def(
      "run_schedule",
      [](const py::array& ev, int side, const LArr& times, const LArr& qty) {
        const auto [p, n] = view<tf::Event>(ev);
        if (times.size() != qty.size()) throw std::invalid_argument("times and qty differ in length");
        std::vector<tf::SliceFill> out;
        {
          py::gil_scoped_release rel;
          out = tf::run_schedule(p, n, static_cast<tf::Side>(side), times.data(), qty.data(),
                                 static_cast<std::size_t>(times.size()));
        }
        return to_bytes(out);
      },
      "events"_a, "side"_a, "times"_a, "qty"_a);

  // ---- backtest ----------------------------------------------------------
  m.def(
      "run_backtest",
      [](const py::array& ev, std::int64_t start_ns, std::int64_t end_ns, int policy, std::int64_t requote_ns,
         std::int64_t latency_ns, double gamma, double k, double A, double half_spread, double sigma_init,
         double sigma_halflife_s, std::int64_t order_size, int max_inventory_lots, double maker_rebate,
         double taker_fee, bool liquidate_at_end, const DArr& fair_adj, int imb_bins, int spread_states,
         double adverse_threshold) {
        const auto [p, n] = view<tf::Event>(ev);
        tf::BacktestConfig c;
        c.fair_adj.assign(fair_adj.data(), fair_adj.data() + fair_adj.size());
        c.imb_bins = imb_bins;
        c.spread_states = spread_states;
        c.adverse_threshold = adverse_threshold;
        c.start_ns = start_ns;
        c.end_ns = end_ns;
        c.policy = static_cast<tf::Policy>(policy);
        c.requote_ns = requote_ns;
        c.latency_ns = latency_ns;
        c.gamma = gamma;
        c.k = k;
        c.A = A;
        c.half_spread = half_spread;
        c.sigma_init = sigma_init;
        c.sigma_halflife_s = sigma_halflife_s;
        c.order_size = order_size;
        c.max_inventory_lots = max_inventory_lots;
        c.maker_rebate = maker_rebate;
        c.taker_fee = taker_fee;
        c.liquidate_at_end = liquidate_at_end;
        tf::BacktestResult r;
        {
          py::gil_scoped_release rel;
          r = tf::run_backtest(p, n, c);
        }
        py::dict d;
        d["fills"] = to_bytes(r.fills);
        d["marks"] = to_bytes(r.marks);
        d["cash"] = r.cash;
        d["rebates"] = r.rebates;
        d["fees"] = r.fees;
        d["liquidation_cost"] = r.liquidation_cost;
        d["final_inventory"] = r.final_inventory;
        d["final_mid"] = r.final_mid;
        d["volume"] = r.volume;
        d["pnl"] = r.pnl;
        return d;
      },
      "events"_a, "start_ns"_a, "end_ns"_a, "policy"_a = 0, "requote_ns"_a = 100'000'000,
      "latency_ns"_a = 100'000, "gamma"_a = 0.1, "k"_a = 100.0, "A"_a = 1.0, "half_spread"_a = 0.01,
      "sigma_init"_a = 0.01, "sigma_halflife_s"_a = 300.0, "order_size"_a = 100, "max_inventory_lots"_a = 10,
      "maker_rebate"_a = 0.0, "taker_fee"_a = 0.003, "liquidate_at_end"_a = true,
      "fair_adj"_a = DArr(0), "imb_bins"_a = 0, "spread_states"_a = 0, "adverse_threshold"_a = 0.0);

  // ---- queue-aware maker ------------------------------------------------
  m.def(
      "run_queue_maker",
      [](const py::array& ev, std::int64_t start_ns, std::int64_t end_ns, std::int64_t latency_ns,
         std::int64_t order_size, int max_inventory_lots, int levels, int max_spread_ticks, double join_imb,
         double keep_imb, double inv_skew, std::int64_t max_join_queue, std::int64_t guard_ahead,
         std::int64_t guard_behind, double maker_rebate, double taker_fee, double sec_fee_rate,
         double taf_per_share, bool liquidate_at_end, std::int64_t mark_every_ns) {
        const auto [p, n] = view<tf::Event>(ev);
        tf::QueueMakerConfig c;
        c.start_ns = start_ns;
        c.end_ns = end_ns;
        c.latency_ns = latency_ns;
        c.order_size = order_size;
        c.max_inventory_lots = max_inventory_lots;
        c.levels = levels;
        c.max_spread_ticks = max_spread_ticks;
        c.join_imb = join_imb;
        c.keep_imb = keep_imb;
        c.inv_skew = inv_skew;
        c.max_join_queue = max_join_queue;
        c.guard_ahead = guard_ahead;
        c.guard_behind = guard_behind;
        c.maker_rebate = maker_rebate;
        c.taker_fee = taker_fee;
        c.sec_fee_rate = sec_fee_rate;
        c.taf_per_share = taf_per_share;
        c.liquidate_at_end = liquidate_at_end;
        c.mark_every_ns = mark_every_ns;
        tf::QueueMakerResult r;
        {
          py::gil_scoped_release rel;
          r = tf::run_queue_maker(p, n, c);
        }
        py::dict d;
        d["fills"] = to_bytes(r.fills);
        d["marks"] = to_bytes(r.marks);
        d["cash"] = r.cash;
        d["rebates"] = r.rebates;
        d["fees"] = r.fees;
        d["liquidation_cost"] = r.liquidation_cost;
        d["final_inventory"] = r.final_inventory;
        d["final_mid"] = r.final_mid;
        d["volume"] = r.volume;
        d["orders"] = r.orders;
        d["cancels"] = r.cancels;
        d["pnl"] = r.pnl;
        return d;
      },
      "events"_a, "start_ns"_a, "end_ns"_a, "latency_ns"_a = 100'000, "order_size"_a = 100,
      "max_inventory_lots"_a = 5, "levels"_a = 1, "max_spread_ticks"_a = 1, "join_imb"_a = 0.0, "keep_imb"_a = 0.0,
      "inv_skew"_a = 0.0, "max_join_queue"_a = 0, "guard_ahead"_a = 0,
      "guard_behind"_a = 0, "maker_rebate"_a = 0.0, "taker_fee"_a = 0.003, "sec_fee_rate"_a = 0.0,
      "taf_per_share"_a = 0.0, "liquidate_at_end"_a = true, "mark_every_ns"_a = 60'000'000'000);

  // ---- Hawkes ------------------------------------------------------------
  m.def(
      "hawkes_loglik",
      [](const DArr& mu, const DArr& alpha, const DArr& beta, const DArr& t, const IArr& mk, double T, bool grad) {
        if (t.size() != mk.size()) throw std::invalid_argument("times and marks differ in length");
        const auto p = params(mu, alpha, beta);
        std::vector<double> g;
        double ll = 0;
        {
          py::gil_scoped_release rel;
          ll = tf::hawkes::loglik(p, t.data(), mk.data(), static_cast<std::size_t>(t.size()), T,
                                  grad ? &g : nullptr);
        }
        return py::make_tuple(ll, py::array_t<double>(static_cast<py::ssize_t>(g.size()), g.data()));
      },
      "mu"_a, "alpha"_a, "beta"_a, "times"_a, "marks"_a, "T"_a, "grad"_a = true);
  m.def(
      "hawkes_loglik_bruteforce",
      [](const DArr& mu, const DArr& alpha, const DArr& beta, const DArr& t, const IArr& mk, double T) {
        const auto p = params(mu, alpha, beta);
        return tf::hawkes::loglik_bruteforce(p, t.data(), mk.data(), static_cast<std::size_t>(t.size()), T);
      },
      "mu"_a, "alpha"_a, "beta"_a, "times"_a, "marks"_a, "T"_a);
  m.def(
      "hawkes_simulate",
      [](const DArr& mu, const DArr& alpha, const DArr& beta, double T, std::uint64_t seed) {
        const auto p = params(mu, alpha, beta);
        tf::hawkes::Sample s;
        {
          py::gil_scoped_release rel;
          s = tf::hawkes::simulate(p, T, seed);
        }
        return py::make_tuple(py::array_t<double>(static_cast<py::ssize_t>(s.times.size()), s.times.data()),
                              py::array_t<std::int32_t>(static_cast<py::ssize_t>(s.marks.size()), s.marks.data()));
      },
      "mu"_a, "alpha"_a, "beta"_a, "T"_a, "seed"_a = 1);
  m.def(
      "hawkes_compensator_increments",
      [](const DArr& mu, const DArr& alpha, const DArr& beta, const DArr& t, const IArr& mk) {
        const auto p = params(mu, alpha, beta);
        const auto v =
            tf::hawkes::compensator_increments(p, t.data(), mk.data(), static_cast<std::size_t>(t.size()));
        return py::array_t<double>(static_cast<py::ssize_t>(v.size()), v.data());
      },
      "mu"_a, "alpha"_a, "beta"_a, "times"_a, "marks"_a);
  m.def(
      "hawkes_intensities",
      [](const DArr& mu, const DArr& alpha, const DArr& beta, const DArr& t, const IArr& mk) {
        const auto p = params(mu, alpha, beta);
        const auto v = tf::hawkes::intensities(p, t.data(), mk.data(), static_cast<std::size_t>(t.size()));
        py::array_t<double> a({t.size(), static_cast<py::ssize_t>(p.dim)});
        std::memcpy(a.mutable_data(), v.data(), v.size() * sizeof(double));
        return a;
      },
      "mu"_a, "alpha"_a, "beta"_a, "times"_a, "marks"_a);

  // ---- sum-of-exponentials Hawkes ----------------------------------------
  m.def(
      "sumexp_loglik",
      [](const DArr& betas, const DArr& mu, const DArr& alpha, const DArr& t, const IArr& mk, double T, bool grad) {
        if (t.size() != mk.size()) throw std::invalid_argument("times and marks differ in length");
        const auto p = sumexp_params(betas, mu, alpha);
        std::vector<double> g;
        double ll = 0;
        {
          py::gil_scoped_release rel;
          ll = tf::hawkes::sumexp_loglik(p, t.data(), mk.data(), static_cast<std::size_t>(t.size()), T,
                                         grad ? &g : nullptr);
        }
        return py::make_tuple(ll, vec_array(g));
      },
      "betas"_a, "mu"_a, "alpha"_a, "times"_a, "marks"_a, "T"_a, "grad"_a = true);
  m.def(
      "sumexp_loglik_bruteforce",
      [](const DArr& betas, const DArr& mu, const DArr& alpha, const DArr& t, const IArr& mk, double T) {
        const auto p = sumexp_params(betas, mu, alpha);
        return tf::hawkes::sumexp_loglik_bruteforce(p, t.data(), mk.data(), static_cast<std::size_t>(t.size()), T);
      },
      "betas"_a, "mu"_a, "alpha"_a, "times"_a, "marks"_a, "T"_a);
  m.def(
      "sumexp_simulate",
      [](const DArr& betas, const DArr& mu, const DArr& alpha, double T, std::uint64_t seed) {
        const auto p = sumexp_params(betas, mu, alpha);
        tf::hawkes::SumExpSample s;
        {
          py::gil_scoped_release rel;
          s = tf::hawkes::sumexp_simulate(p, T, seed);
        }
        return py::make_tuple(vec_array(s.times), vec_array(s.marks));
      },
      "betas"_a, "mu"_a, "alpha"_a, "T"_a, "seed"_a = 1);
  m.def(
      "sumexp_compensator_increments",
      [](const DArr& betas, const DArr& mu, const DArr& alpha, const DArr& t, const IArr& mk) {
        const auto p = sumexp_params(betas, mu, alpha);
        return vec_array(
            tf::hawkes::sumexp_compensator_increments(p, t.data(), mk.data(), static_cast<std::size_t>(t.size())));
      },
      "betas"_a, "mu"_a, "alpha"_a, "times"_a, "marks"_a);

  // ---- queue-reactive simulator --------------------------------------------
  m.def(
      "qr_simulate",
      [](int bins, double bin_shares, const DArr& rates, const LArr& sizes, const LArr& size_offset,
         const LArr& reinit, double theta, double tick, double mid0, double T, double step, std::uint64_t seed,
         const LArr& reinit_new, const LArr& reinit_old) {
        tf::qr::Model mdl;
        mdl.bins = bins;
        mdl.bin_shares = bin_shares;
        mdl.rates.assign(rates.data(), rates.data() + rates.size());
        mdl.sizes.assign(sizes.data(), sizes.data() + sizes.size());
        mdl.size_offset.assign(size_offset.data(), size_offset.data() + size_offset.size());
        mdl.reinit.assign(reinit.data(), reinit.data() + reinit.size());
        mdl.reinit_new.assign(reinit_new.data(), reinit_new.data() + reinit_new.size());
        mdl.reinit_old.assign(reinit_old.data(), reinit_old.data() + reinit_old.size());
        mdl.theta = theta;
        mdl.tick = tick;
        if (!mdl.valid()) throw std::invalid_argument("invalid queue-reactive model");
        tf::qr::Path path;
        {
          py::gil_scoped_release rel;
          path = tf::qr::simulate(mdl, mid0, T, step, seed);
        }
        py::dict d;
        d["mid"] = vec_array(path.grid_mid);
        d["bid_q"] = vec_array(path.grid_bid_q);
        d["ask_q"] = vec_array(path.grid_ask_q);
        d["change_times"] = vec_array(path.change_times);
        d["change_sign"] = vec_array(path.change_sign);
        d["events"] = path.events;
        d["limit"] = path.counts[0];
        d["cancel"] = path.counts[1];
        d["market"] = path.counts[2];
        return d;
      },
      "bins"_a, "bin_shares"_a, "rates"_a, "sizes"_a, "size_offset"_a, "reinit"_a, "theta"_a, "tick"_a,
      "mid0"_a, "T"_a, "step"_a, "seed"_a = 1, "reinit_new"_a = LArr(0), "reinit_old"_a = LArr(0));

  // ---- quoting -----------------------------------------------------------
  m.def(
      "quote_as",
      [](double q, double sigma, double gamma, double k, double tau) {
        const auto o = tf::quoting::avellaneda_stoikov(q, sigma, gamma, k, tau);
        return py::make_tuple(o.bid, o.ask);
      },
      "q"_a, "sigma"_a, "gamma"_a, "k"_a, "tau"_a);
  m.def(
      "quote_glft",
      [](double q, double sigma, double gamma, double k, double A) {
        const auto o = tf::quoting::glft_asymptotic(q, sigma, gamma, k, A);
        return py::make_tuple(o.bid, o.ask);
      },
      "q"_a, "sigma"_a, "gamma"_a, "k"_a, "A"_a);

  // ---- interactive book (also used to measure binding overhead) -----------
  py::class_<tf::MatchingEngine>(m, "MatchingEngine")
      .def(py::init<std::size_t>(), "reserve_orders"_a = 1 << 16)
      .def(
          "submit_limit",
          [](tf::MatchingEngine& e, tf::OrderId id, int side, tf::Price price, tf::Qty qty) {
            std::vector<tf::Fill> f;
            const tf::Qty rested = e.submit_limit(id, static_cast<tf::Side>(side), price, qty, f);
            py::list fills;
            for (const auto& x : f) fills.append(py::make_tuple(x.maker, x.price, x.qty));
            return py::make_tuple(rested, fills);
          },
          "id"_a, "side"_a, "price"_a, "qty"_a)
      .def(
          "submit_market",
          [](tf::MatchingEngine& e, tf::OrderId id, int side, tf::Qty qty) {
            std::vector<tf::Fill> f;
            return e.submit_market(id, static_cast<tf::Side>(side), qty, f);
          },
          "id"_a, "side"_a, "qty"_a)
      .def("cancel", &tf::MatchingEngine::cancel, "id"_a, "qty"_a)
      .def("remove", &tf::MatchingEngine::remove, "id"_a)
      .def("best_bid", [](const tf::MatchingEngine& e) { return e.book().best_bid(); })
      .def("best_ask", [](const tf::MatchingEngine& e) { return e.book().best_ask(); })
      .def("order_count", [](const tf::MatchingEngine& e) { return e.book().order_count(); })
      .def(
          "depth",
          [](const tf::MatchingEngine& e, int side, std::size_t n) {
            py::list out;
            for (const auto& l : e.book().depth(static_cast<tf::Side>(side), n))
              out.append(py::make_tuple(l.price, l.qty, l.count));
            return out;
          },
          "side"_a, "levels"_a = 5);
}
