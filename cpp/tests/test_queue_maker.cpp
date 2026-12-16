#include <gtest/gtest.h>

#include <vector>

#include "tickforge/queue_maker.hpp"
#include "tickforge/replay.hpp"

using tf::Event;
using tf::EventType;
using tf::QueueMakerConfig;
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
constexpr tf::Timestamp O = tf::kOpenNs;
constexpr tf::Timestamp ms = 1'000'000;
constexpr tf::Timestamp us = 1'000;

QueueMakerConfig cfg() {
  QueueMakerConfig c;
  c.start_ns = O;
  c.end_ns = O + 1'000 * ms;
  c.latency_ns = 100 * us;
  c.max_spread_ticks = 2;  // the test book is 99.99 x 100.01
  c.taker_fee = 0.0;
  c.liquidate_at_end = false;
  return c;
}

// 99.99 x 300 bid, 100.01 x 300 ask before the start; a far-away add at the start
// gives the maker its first decision, so it joins both touches behind 300 shares.
std::vector<Event> base() {
  return {
      ev(EventType::Add, O - ms, 1, Side::Buy, 999'900, 300),
      ev(EventType::Add, O - ms, 2, Side::Sell, 1'000'100, 300),
      ev(EventType::Add, O, 9, Side::Sell, 1'000'500, 100),
  };
}
}  // namespace

TEST(QueueMaker, WaitsForTheQueueAheadAndFillsFromOrdersBehind) {
  auto e = base();
  e.push_back(ev(EventType::Add, O + 500 * ms, 3, Side::Buy, 999'900, 500));  // behind us
  e.push_back(ev(EventType::Execute, O + 600 * ms, 1, Side::Buy, 0, 300));   // the queue ahead
  e.push_back(ev(EventType::Execute, O + 700 * ms, 3, Side::Buy, 0, 200));   // reaches us
  const auto r = tf::run_queue_maker(e.data(), e.size(), cfg());
  ASSERT_EQ(r.fills.size(), 1u);
  EXPECT_EQ(r.fills[0].ts, O + 700 * ms);
  EXPECT_EQ(r.fills[0].price, 999'900);
  EXPECT_EQ(r.fills[0].qty, 100);
  EXPECT_EQ(r.fills[0].side, static_cast<std::uint8_t>(Side::Buy));
  EXPECT_DOUBLE_EQ(r.fills[0].ahead_at_entry, 300.0);
  EXPECT_EQ(r.final_inventory, 100);
}

TEST(QueueMaker, OnlyAHiddenPrintThroughOurPriceFillsUs) {
  auto at = base();
  at.push_back(ev(EventType::HiddenTrade, O + 600 * ms, 77, Side::Buy, 999'900, 100));
  EXPECT_EQ(tf::run_queue_maker(at.data(), at.size(), cfg()).fills.size(), 0u);
  auto through = base();
  through.push_back(ev(EventType::HiddenTrade, O + 600 * ms, 77, Side::Buy, 999'800, 100));
  const auto r = tf::run_queue_maker(through.data(), through.size(), cfg());
  ASSERT_EQ(r.fills.size(), 1u);
  EXPECT_EQ(r.fills[0].price, 999'900);
  EXPECT_EQ(r.fills[0].source, 3);
}

TEST(QueueMaker, OrderIsFillableUntilItsCancelArrives) {
  auto c = cfg();
  c.keep_imb = 0.3;
  auto e = base();
  // The bid queue shrinks to 50 against 300: share 0.14 < 0.3, so we cancel at
  // O+200ms; the cancel reaches the book 100 us later.
  e.push_back(ev(EventType::Cancel, O + 200 * ms, 1, Side::Buy, 0, 250));
  auto in_flight = e;
  in_flight.push_back(ev(EventType::HiddenTrade, O + 200 * ms + 60 * us, 77, Side::Buy, 999'800, 100));
  const auto r1 = tf::run_queue_maker(in_flight.data(), in_flight.size(), c);
  EXPECT_EQ(r1.cancels, 1);
  ASSERT_EQ(r1.fills.size(), 1u);
  auto landed = e;
  landed.push_back(ev(EventType::HiddenTrade, O + 300 * ms, 77, Side::Buy, 999'800, 100));
  const auto r2 = tf::run_queue_maker(landed.data(), landed.size(), c);
  EXPECT_EQ(r2.fills.size(), 0u);
}

TEST(QueueMaker, DeeperOrdersKeepTheirPriorityWhenTheTouchMoves) {
  auto c = cfg();
  c.levels = 2;
  auto e = base();
  e.insert(e.begin() + 2, ev(EventType::Add, O - ms, 4, Side::Buy, 999'800, 200));
  // A new best bid at 100.00: our 99.99 bid is now one level deep and stays;
  // our 99.98 bid is two deep and is cancelled; we join the new touch.
  e.push_back(ev(EventType::Add, O + 100 * ms, 5, Side::Buy, 1'000'000, 100));
  e.push_back(ev(EventType::Add, O + 150 * ms, 6, Side::Buy, 999'900, 400));  // behind our 99.99
  e.push_back(ev(EventType::Execute, O + 200 * ms, 5, Side::Buy, 0, 100));    // 100.00 queue ahead
  e.push_back(ev(EventType::Execute, O + 250 * ms, 1, Side::Buy, 0, 300));    // 99.99 queue ahead
  e.push_back(ev(EventType::Execute, O + 300 * ms, 6, Side::Buy, 0, 100));    // reaches our 99.99
  const auto r = tf::run_queue_maker(e.data(), e.size(), c);
  // Two cancels: the 99.98 bid when the touch moved up, and our 100.00 bid once the
  // real 100.00 queue emptied and left it alone above the market.
  EXPECT_EQ(r.cancels, 2);
  std::int64_t at_9999 = 0;
  for (const auto& f : r.fills) {
    if (f.price == 999'900) at_9999 += f.qty;
  }
  EXPECT_EQ(at_9999, 100);
}

TEST(QueueMaker, InventoryNeverExceedsTheCap) {
  auto c = cfg();
  c.max_inventory_lots = 1;
  auto e = base();
  for (int i = 0; i < 5; ++i) {
    e.push_back(ev(EventType::HiddenTrade, O + (100 + 100 * i) * ms, 70 + static_cast<tf::OrderId>(i), Side::Buy,
                   999'800, 100));
  }
  const auto r = tf::run_queue_maker(e.data(), e.size(), c);
  EXPECT_EQ(r.final_inventory, 100);
  for (const auto& f : r.fills) EXPECT_LE(f.inventory_after, 100);
}

TEST(QueueMaker, SalesPaySecAndTafAndEarnTheRebate) {
  auto c = cfg();
  c.maker_rebate = 0.002;
  c.sec_fee_rate = 20.70e-6;
  c.taf_per_share = 0.000119;
  auto e = base();
  e.push_back(ev(EventType::HiddenTrade, O + 600 * ms, 77, Side::Buy, 1'000'200, 100));
  const auto r = tf::run_queue_maker(e.data(), e.size(), c);
  ASSERT_EQ(r.fills.size(), 1u);
  const double gross = 100.01 * 100;
  EXPECT_NEAR(r.cash, gross - 20.70e-6 * gross - 0.0119 + 0.2, 1e-9);
  EXPECT_NEAR(r.fees, 20.70e-6 * gross + 0.0119, 1e-12);
  EXPECT_NEAR(r.rebates, 0.2, 1e-12);
}

TEST(QueueMaker, MarkoutsUseTheMidOneAndTenSecondsLater) {
  auto e = base();
  e.push_back(ev(EventType::HiddenTrade, O + 100 * ms, 77, Side::Buy, 999'800, 100));
  e.push_back(ev(EventType::Add, O + 500 * ms, 10, Side::Buy, 1'000'000, 100));   // mid 100.005
  e.push_back(ev(EventType::Add, O + 5'000 * ms, 11, Side::Sell, 1'000'500, 1));  // after +1s
  e.push_back(ev(EventType::Delete, O + 8'000 * ms, 10, Side::Buy, 0, 0));       // mid 100.00
  e.push_back(ev(EventType::Add, O + 20'000 * ms, 12, Side::Sell, 1'000'500, 1));  // after +10s
  auto c = cfg();
  c.end_ns = O + 30'000 * ms;
  const auto r = tf::run_queue_maker(e.data(), e.size(), c);
  ASSERT_GE(r.fills.size(), 1u);
  EXPECT_NEAR(r.fills[0].mid, 100.0, 1e-9);
  EXPECT_NEAR(r.fills[0].mid_1s, 100.005, 1e-9);
  EXPECT_NEAR(r.fills[0].mid_10s, 100.0, 1e-9);
}
