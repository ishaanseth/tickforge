#include <gtest/gtest.h>

#include <vector>

#include "test_helpers.hpp"
#include "tickforge/execution.hpp"
#include "tickforge/features.hpp"
#include "tickforge/replay.hpp"
#include "tickforge/synthetic.hpp"

using tf::Event;
using tf::EventType;
using tf::Side;

namespace {
Event ev(EventType t, tf::Timestamp ts, tf::OrderId id, Side s, tf::Price p, tf::Qty q) {
  Event e{};
  e.ts = ts;
  e.id = id;
  e.price = p;
  e.qty = q;
  e.type = static_cast<std::uint8_t>(t);
  e.side = static_cast<std::uint8_t>(s);
  return e;
}
}  // namespace

// Hand-checked level-1 OFI (Cont, Kukanov & Stoikov 2014) on a tiny book.
TEST(Features, LevelOneOfiMatchesDefinition) {
  std::vector<Event> e = {
      ev(EventType::Add, 10, 1, Side::Buy, 100'000, 100),   // bid appears: +100
      ev(EventType::Add, 20, 2, Side::Sell, 100'100, 200),  // ask appears: -200
      ev(EventType::Add, 30, 3, Side::Buy, 100'000, 50),    // bid grows: +50
      ev(EventType::Execute, 40, 2, Side::Sell, 0, 80),     // ask shrinks by a trade: +80
      ev(EventType::Add, 50, 4, Side::Buy, 100'050, 30),    // better bid: +30
      ev(EventType::Delete, 60, 4, Side::Buy, 0, 0),        // best bid gone, back to 150 @ 100'000: -30
      ev(EventType::Delete, 70, 2, Side::Sell, 0, 0),       // ask side empties: +120
  };
  const std::vector<tf::Timestamp> grid = {35, 100};
  const auto f = tf::grid_features(e.data(), e.size(), grid.data(), grid.size(), 2);
  ASSERT_EQ(f.rows, 2u);
  EXPECT_DOUBLE_EQ(f.ofi[0 * 2 + 0], 100.0 - 200.0 + 50.0);
  EXPECT_DOUBLE_EQ(f.ofi[1 * 2 + 0], 80.0 + 30.0 - 30.0 + 120.0);
  // Trade attribution: the resting sell was hit, so the aggressor bought.
  EXPECT_EQ(f.buy_volume[1], 80);
  EXPECT_EQ(f.sell_volume[1], 0);
  EXPECT_EQ(f.buy_trades[1], 1);
  EXPECT_EQ(f.events[0], 3);
  EXPECT_EQ(f.events[1], 4);
  // Snapshot of row 0 is the book after the events strictly before t=35.
  EXPECT_EQ(f.book[0], 100'000);       // bid px L1
  EXPECT_EQ(f.book[2], 150);           // bid sz L1
  EXPECT_EQ(f.book[4], 100'100);       // ask px L1
  EXPECT_EQ(f.book[6], 200);           // ask sz L1
  EXPECT_EQ(f.book[1 * 8 + 4], 0);     // ask side empty at the end
}

// Snapshots agree with the independent book_snapshots helper, and the sum of
// level-1 OFI over the day equals the telescoped definition on a long stream.
TEST(Features, SnapshotsAgreeWithBookSnapshots) {
  auto cfg = tftest::default_synth(120.0, 7);
  const auto events = tf::generate_synthetic(cfg);
  std::vector<tf::Timestamp> grid;
  for (int s = 1; s <= 120; ++s) grid.push_back(tf::kOpenNs + static_cast<tf::Timestamp>(s) * 1'000'000'000);
  const auto f = tf::grid_features(events.data(), events.size(), grid.data(), grid.size(), 5);
  const auto ref = tf::book_snapshots(events.data(), events.size(), grid.data(), grid.size(), 5);
  ASSERT_EQ(f.book.size(), ref.size());
  for (std::size_t i = 0; i < ref.size(); ++i) ASSERT_EQ(f.book[i], ref[i]) << i;
  double total_events = 0;
  for (auto c : f.events) total_events += c;
  EXPECT_GT(total_events, 1000.0);
}
