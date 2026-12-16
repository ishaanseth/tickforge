// Throughput micro-benchmarks (Google Benchmark). Every input is generated in
// the fixture, so numbers are reproducible on any machine.
#include <benchmark/benchmark.h>

#include <random>
#include <vector>

#include "../tests/test_helpers.hpp"
#include "tickforge/features.hpp"
#include "tickforge/hawkes.hpp"
#include "tickforge/hawkes_sumexp.hpp"
#include "tickforge/itch.hpp"
#include "tickforge/matching_engine.hpp"
#include "tickforge/replay.hpp"

namespace {

// Steady-state book with `depth` resting orders; each iteration adds one order
// at a random level near the touch and cancels a random resting one.
void BM_AddCancel(benchmark::State& st) {
  const auto depth = static_cast<std::size_t>(st.range(0));
  tf::OrderBook b(depth * 2);
  std::mt19937_64 rng(1);
  std::vector<tf::OrderId> live;
  tf::OrderId id = 1;
  auto add = [&] {
    const tf::Side s = (rng() & 1) ? tf::Side::Buy : tf::Side::Sell;
    const tf::Price p = s == tf::Side::Buy ? 999'900 - static_cast<tf::Price>(rng() % 20) * 100
                                           : 1'000'000 + static_cast<tf::Price>(rng() % 20) * 100;
    b.add(id, s, p, 100);
    live.push_back(id++);
  };
  for (std::size_t i = 0; i < depth; ++i) add();
  for (auto _ : st) {
    add();
    const std::size_t k = rng() % live.size();
    b.remove(live[k]);
    live[k] = live.back();
    live.pop_back();
  }
  st.SetItemsProcessed(st.iterations() * 2);
}
BENCHMARK(BM_AddCancel)->Arg(1'000)->Arg(100'000);

void BM_ExecuteFront(benchmark::State& st) {
  tf::OrderBook b(1 << 20);
  tf::OrderId id = 1;
  for (int i = 0; i < 1'000'000; ++i) b.add(id++, tf::Side::Sell, 1'000'000 + (i % 10) * 100, 100);
  for (auto _ : st) {
    const auto f = b.front(tf::Side::Sell);
    b.execute(*f, 100);
    b.add(id++, tf::Side::Sell, 1'000'900, 100);
  }
  st.SetItemsProcessed(st.iterations() * 2);
}
BENCHMARK(BM_ExecuteFront);

void BM_MatchMarketOrder(benchmark::State& st) {
  tf::MatchingEngine m(1 << 20);
  std::vector<tf::Fill> fills;
  tf::OrderId id = 1;
  std::mt19937_64 rng(2);
  for (int i = 0; i < 100'000; ++i) m.submit_limit(id++, tf::Side::Sell, 1'000'000 + (i % 50) * 100, 100, fills);
  for (auto _ : st) {
    fills.clear();
    m.submit_market(id++, tf::Side::Buy, 300, fills);
    for (int k = 0; k < 3; ++k)
      m.submit_limit(id++, tf::Side::Sell, 1'000'000 + static_cast<tf::Price>(rng() % 50) * 100, 100, fills);
    benchmark::DoNotOptimize(fills.data());
  }
  st.SetItemsProcessed(st.iterations() * 4);
}
BENCHMARK(BM_MatchMarketOrder);

const std::vector<tf::Event>& synthetic_day() {
  static const auto ev = tf::generate_synthetic(tftest::default_synth(1800.0, 42));
  return ev;
}

void BM_Replay(benchmark::State& st) {
  const auto& ev = synthetic_day();
  const bool tape = st.range(0) != 0;
  std::vector<tf::TapeRow> rows;
  for (auto _ : st) {
    tf::Replayer r(1 << 16);
    rows.clear();
    r.apply_all(ev.data(), ev.size(), tape ? &rows : nullptr);
    auto events = r.stats().events;
    benchmark::DoNotOptimize(events);
  }
  st.SetItemsProcessed(st.iterations() * static_cast<std::int64_t>(ev.size()));
}
BENCHMARK(BM_Replay)->Arg(0)->Arg(1)->Unit(benchmark::kMillisecond);

void BM_ItchDecode(benchmark::State& st) {
  // A framed in-memory ITCH stream of adds, executes and deletes.
  std::vector<std::uint8_t> buf;
  for (int i = 0; i < 100'000; ++i) {
    const auto id = static_cast<tf::OrderId>(i + 1);
    for (const auto& b : {tf::itch::encode_add(1, i, id, tf::Side::Buy, 100, "AAPL", 1'000'000),
                          tf::itch::encode_execute(1, i, id, 50, static_cast<std::uint64_t>(i)),
                          tf::itch::encode_delete(1, i, id)}) {
      const auto fr = tf::itch::frame(b);
      buf.insert(buf.end(), fr.begin(), fr.end());
    }
  }
  std::uint64_t sink = 0;
  for (auto _ : st) {
    tf::itch::Stats stats;
    std::size_t pos = 0;
    while (pos + 2 <= buf.size()) {
      const auto len = static_cast<std::size_t>(tf::itch::be(&buf[pos], 2));
      tf::itch::decode_message(
          &buf[pos + 2], len, [](std::uint16_t) { return true; }, [&](const tf::Event& e) { sink += e.id; },
          nullptr, stats);
      pos += 2 + len;
    }
    benchmark::DoNotOptimize(sink);
  }
  st.SetItemsProcessed(st.iterations() * 300'000);
  st.SetBytesProcessed(st.iterations() * static_cast<std::int64_t>(buf.size()));
}
BENCHMARK(BM_ItchDecode)->Unit(benchmark::kMillisecond);

void BM_HawkesLoglik(benchmark::State& st) {
  const auto p = tftest::default_flow();
  static const auto s = tf::hawkes::simulate(p, 600.0, 3);
  std::vector<double> g;
  for (auto _ : st) {
    benchmark::DoNotOptimize(
        tf::hawkes::loglik(p, s.times.data(), s.marks.data(), s.times.size(), 600.0, st.range(0) ? &g : nullptr));
  }
  st.SetItemsProcessed(st.iterations() * static_cast<std::int64_t>(s.times.size()));
}
BENCHMARK(BM_HawkesLoglik)->Arg(0)->Arg(1)->Unit(benchmark::kMillisecond);

void BM_HawkesSimulate(benchmark::State& st) {
  const auto p = tftest::default_flow();
  std::uint64_t seed = 1;
  std::int64_t n = 0;
  for (auto _ : st) {
    const auto s = tf::hawkes::simulate(p, 300.0, seed++);
    n += static_cast<std::int64_t>(s.times.size());
  }
  st.SetItemsProcessed(n);
}
BENCHMARK(BM_HawkesSimulate)->Unit(benchmark::kMillisecond);

// Multi-level OFI and book snapshots on a 100 ms grid, 10 levels, over a
// simulated 30-minute session.
void BM_GridFeatures(benchmark::State& st) {
  const auto& ev = synthetic_day();
  const tf::Timestamp t0 = ev.front().ts, t1 = ev.back().ts + 1;
  std::vector<tf::Timestamp> grid;
  for (tf::Timestamp t = t0; t < t1; t += 100'000'000) grid.push_back(t);
  grid.push_back(t1);
  for (auto _ : st) {
    auto g = tf::grid_features(ev.data(), ev.size(), grid.data(), grid.size(), 10);
    benchmark::DoNotOptimize(g.ofi.data());
  }
  st.SetItemsProcessed(st.iterations() * static_cast<std::int64_t>(ev.size()));
}
BENCHMARK(BM_GridFeatures)->Unit(benchmark::kMillisecond);

// 6-d Hawkes with a 6-term exponential mixture per kernel (D*D*K = 216 kernel
// weights): one log-likelihood pass, with and without the gradient.
void BM_SumExpLoglik(benchmark::State& st) {
  static const auto data = [] {
    tf::hawkes::SumExpParams p;
    p.dim = 6;
    p.betas = {0.3, 3.0, 30.0, 300.0, 3000.0, 30000.0};
    p.mu.assign(6, 2.0);
    p.alpha.assign(6 * 6 * 6, 0.012);
    return std::make_pair(p, tf::hawkes::sumexp_simulate(p, 300.0, 5));
  }();
  const auto& [p, s] = data;
  std::vector<double> g;
  for (auto _ : st) {
    benchmark::DoNotOptimize(tf::hawkes::sumexp_loglik(p, s.times.data(), s.marks.data(), s.times.size(), 300.0,
                                                        st.range(0) ? &g : nullptr));
  }
  st.SetItemsProcessed(st.iterations() * static_cast<std::int64_t>(s.times.size()));
}
BENCHMARK(BM_SumExpLoglik)->Arg(0)->Arg(1)->Unit(benchmark::kMillisecond);

}  // namespace

BENCHMARK_MAIN();
