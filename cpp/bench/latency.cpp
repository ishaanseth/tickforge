// Per-message latency distribution of book replay (with full tape resolution),
// measured with steady_clock around every single apply(). Prints JSON.
//   tf_latency [file.tfev]     (synthetic 30-minute stream if no file)
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <string>
#include <vector>

#include "../tests/test_helpers.hpp"
#include "tickforge/event_io.hpp"
#include "tickforge/replay.hpp"

int main(int argc, char** argv) {
  const std::vector<tf::Event> ev =
      argc > 1 ? tf::read_events(argv[1]) : tf::generate_synthetic(tftest::default_synth(1800.0, 42));
  const std::string source = argc > 1 ? argv[1] : "synthetic(1800s, seed 42)";
  using clk = std::chrono::steady_clock;
  // Clock overhead, measured the same way and reported (not subtracted).
  std::vector<std::int64_t> overhead(100'000);
  for (auto& o : overhead) {
    const auto a = clk::now();
    const auto b = clk::now();
    o = std::chrono::duration_cast<std::chrono::nanoseconds>(b - a).count();
  }
  std::sort(overhead.begin(), overhead.end());

  std::vector<std::int64_t> lat(ev.size());
  tf::Replayer warm(1 << 20);  // warm caches and the allocator once
  warm.apply_all(ev.data(), ev.size());
  tf::Replayer rep(1 << 20);
  std::vector<tf::TapeRow> rows;
  rows.reserve(4);
  for (std::size_t i = 0; i < ev.size(); ++i) {
    rows.clear();
    const auto a = clk::now();
    rep.apply(ev[i], &rows);
    const auto b = clk::now();
    lat[i] = std::chrono::duration_cast<std::chrono::nanoseconds>(b - a).count();
  }
  std::sort(lat.begin(), lat.end());
  auto pct = [&](const std::vector<std::int64_t>& v, double p) {
    return v[std::min(v.size() - 1, static_cast<std::size_t>(p * static_cast<double>(v.size())))];
  };
  std::printf(
      "{\"source\": \"%s\", \"messages\": %zu, \"p50_ns\": %lld, \"p90_ns\": %lld, \"p99_ns\": %lld, "
      "\"p999_ns\": %lld, \"max_ns\": %lld, \"clock_overhead_p50_ns\": %lld}\n",
      source.c_str(), ev.size(), static_cast<long long>(pct(lat, 0.5)), static_cast<long long>(pct(lat, 0.9)),
      static_cast<long long>(pct(lat, 0.99)), static_cast<long long>(pct(lat, 0.999)),
      static_cast<long long>(lat.back()), static_cast<long long>(pct(overhead, 0.5)));
  return 0;
}
