// tf_replay: rebuild the book from a .tfev file and print the invariant audit
// as JSON.   tf_replay <file.tfev>
#include <chrono>
#include <cstdio>
#include <iostream>

#include "tickforge/event_io.hpp"
#include "tickforge/replay.hpp"

int main(int argc, char** argv) {
  if (argc != 2) {
    std::cerr << "usage: tf_replay <file.tfev>\n";
    return 2;
  }
  const auto ev = tf::read_events(argv[1]);
  tf::Replayer rep(1 << 20);
  const auto t0 = std::chrono::steady_clock::now();
  rep.apply_all(ev.data(), ev.size());
  const double secs = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
  const auto& s = rep.stats();
  std::printf(
      "{\"events\": %llu, \"seconds\": %.4f, \"events_per_sec\": %.0f, \"adds\": %llu, \"executes\": %llu, "
      "\"executes_with_price\": %llu, \"cancels\": %llu, \"deletes\": %llu, \"replaces\": %llu, "
      "\"hidden_trades\": %llu, \"cross_trades\": %llu, \"unknown_refs\": %llu, \"duplicate_adds\": %llu, "
      "\"over_executions\": %llu, \"over_cancels\": %llu, \"regular_executes\": %llu, "
      "\"exec_not_at_best\": %llu, \"exec_not_at_front\": %llu, \"crossed_events_regular\": %llu, "
      "\"non_monotonic_ts\": %llu, \"conserved\": %s, \"resting_orders_at_end\": %zu}\n",
      static_cast<unsigned long long>(s.events), secs, static_cast<double>(s.events) / secs,
      static_cast<unsigned long long>(s.adds), static_cast<unsigned long long>(s.executes),
      static_cast<unsigned long long>(s.executes_with_price), static_cast<unsigned long long>(s.cancels),
      static_cast<unsigned long long>(s.deletes), static_cast<unsigned long long>(s.replaces),
      static_cast<unsigned long long>(s.hidden_trades), static_cast<unsigned long long>(s.cross_trades),
      static_cast<unsigned long long>(s.unknown_refs), static_cast<unsigned long long>(s.duplicate_adds),
      static_cast<unsigned long long>(s.over_executions), static_cast<unsigned long long>(s.over_cancels),
      static_cast<unsigned long long>(s.regular_executes), static_cast<unsigned long long>(s.exec_not_at_best),
      static_cast<unsigned long long>(s.exec_not_at_front),
      static_cast<unsigned long long>(s.crossed_events_regular),
      static_cast<unsigned long long>(s.non_monotonic_ts), rep.conserved() ? "true" : "false",
      rep.book().order_count());
  return 0;
}
