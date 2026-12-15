#include <gtest/gtest.h>

#include <vector>

#include "test_helpers.hpp"
#include "tickforge/replay.hpp"

using tf::Event;
using tf::EventType;
using tf::Replayer;
using tf::Side;
using tf::TapeRow;

namespace {
Event ev(EventType t, tf::Timestamp ts, tf::OrderId id, Side s, tf::Price p, tf::Qty q, tf::OrderId aux = 0) {
  Event e{};
  e.ts = ts;
  e.id = id;
  e.new_id = aux;
  e.price = p;
  e.qty = q;
  e.type = static_cast<std::uint8_t>(t);
  e.side = static_cast<std::uint8_t>(s);
  return e;
}
constexpr tf::Timestamp T = tf::kOpenNs + 1000;
}  // namespace

TEST(Replay, TapeResolvesQueuePosition) {
  Replayer r;
  std::vector<TapeRow> tape;
  r.apply(ev(EventType::Add, T, 1, Side::Sell, 1000, 100), &tape);
  r.apply(ev(EventType::Add, T + 1, 2, Side::Sell, 1000, 200), &tape);
  r.apply(ev(EventType::Add, T + 2, 3, Side::Buy, 990, 300), &tape);
  r.apply(ev(EventType::Cancel, T + 3, 2, Side::Buy, 0, 50), &tape);  // side resolved from book
  r.apply(ev(EventType::Execute, T + 4, 1, Side::Buy, 0, 100), &tape);
  ASSERT_EQ(tape.size(), 5u);
  EXPECT_EQ(tape[1].ahead, 100);
  EXPECT_EQ(tape[3].side, static_cast<std::uint8_t>(Side::Sell));
  EXPECT_EQ(tape[3].ahead, 100);
  EXPECT_EQ(tape[3].price, 1000);
  EXPECT_TRUE(tape[4].flags & tf::tape_flags::kAtFront);
  EXPECT_TRUE(tape[4].flags & tf::tape_flags::kAtBest);
  EXPECT_EQ(tape[4].ask, 1000);
  EXPECT_EQ(tape[4].ask_size, 150);
  EXPECT_EQ(tape[4].bid, 990);
  EXPECT_EQ(r.stats().exec_not_at_front, 0u);
  EXPECT_TRUE(r.conserved());
}

TEST(Replay, ReplaceEmitsOutAndIn) {
  Replayer r;
  std::vector<TapeRow> tape;
  r.apply(ev(EventType::Add, T, 1, Side::Buy, 1000, 100), &tape);
  r.apply(ev(EventType::Replace, T + 1, 1, Side::Buy, 1001, 300, 2), &tape);
  ASSERT_EQ(tape.size(), 3u);
  EXPECT_TRUE(tape[1].flags & tf::tape_flags::kReplaceOut);
  EXPECT_EQ(tape[1].qty, 100);
  EXPECT_TRUE(tape[2].flags & tf::tape_flags::kReplaceIn);
  EXPECT_EQ(tape[2].id, 2u);
  EXPECT_EQ(*r.book().best_bid(), 1001);
  EXPECT_TRUE(r.conserved());
}

TEST(Replay, CountsAnomalies) {
  Replayer r;
  r.apply(ev(EventType::Add, T, 1, Side::Buy, 1000, 100));
  r.apply(ev(EventType::Add, T, 1, Side::Buy, 1000, 100));      // duplicate
  r.apply(ev(EventType::Execute, T, 7, Side::Buy, 0, 100));     // unknown ref
  r.apply(ev(EventType::Add, T + 1, 2, Side::Buy, 999, 100));
  r.apply(ev(EventType::Execute, T + 2, 2, Side::Buy, 0, 50));  // not at best
  r.apply(ev(EventType::Cancel, T + 3, 1, Side::Buy, 0, 500));  // over-cancel
  r.apply(ev(EventType::Add, T + 1, 3, Side::Sell, 998, 100));  // crosses, and ts goes back
  const auto& s = r.stats();
  EXPECT_EQ(s.duplicate_adds, 1u);
  EXPECT_EQ(s.unknown_refs, 1u);
  EXPECT_EQ(s.exec_not_at_best, 1u);
  EXPECT_EQ(s.over_cancels, 1u);
  EXPECT_EQ(s.non_monotonic_ts, 1u);
  EXPECT_EQ(s.crossed_events_regular, 1u);
  EXPECT_TRUE(r.conserved());
}

// The synthetic generator drives a real matching engine, so replaying its
// event stream must satisfy every exchange invariant exactly.
TEST(ReplayInvariant, SyntheticStreamIsClean) {
  for (std::uint64_t seed : {1ULL, 2ULL, 3ULL}) {
    const auto events = tf::generate_synthetic(tftest::default_synth(300.0, seed));
    ASSERT_GT(events.size(), 5000u);
    Replayer r;
    std::vector<TapeRow> tape;
    r.apply_all(events.data(), events.size(), &tape);
    const auto& s = r.stats();
    EXPECT_EQ(s.unknown_refs, 0u);
    EXPECT_EQ(s.duplicate_adds, 0u);
    EXPECT_EQ(s.over_executions, 0u);
    EXPECT_EQ(s.over_cancels, 0u);
    EXPECT_EQ(s.exec_not_at_best, 0u);
    EXPECT_EQ(s.exec_not_at_front, 0u);  // generator executes in strict FIFO
    EXPECT_EQ(s.crossed_events_regular, 0u);
    EXPECT_EQ(s.non_monotonic_ts, 0u);
    EXPECT_TRUE(r.conserved());
    EXPECT_GT(s.regular_executes, 100u);
  }
}
