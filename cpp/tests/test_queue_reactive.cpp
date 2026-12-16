#include <gtest/gtest.h>

#include <cmath>
#include <numeric>
#include <vector>

#include "tickforge/queue_reactive.hpp"

using tf::qr::Model;

namespace {

// Two bins (small/large queue) with unit sizes: large queues attract cancels,
// small queues attract limit orders, so queues stay finite.
Model toy(double market_rate) {
  Model m;
  m.bins = 2;
  m.bin_shares = 5.0;
  // rates[type*bins + bin]: limit, cancel, market
  m.rates = {2.0, 1.0,  //
             0.5, 2.0,  //
             market_rate, market_rate};
  m.sizes = {1, 1, 1, 1, 1, 1};
  m.size_offset = {0, 1, 2, 3, 4, 5, 6};
  m.reinit = {3, 4, 5};
  m.tick = 0.01;
  return m;
}

}  // namespace

TEST(QueueReactive, Validates) {
  auto m = toy(0.5);
  EXPECT_TRUE(m.valid());
  m.size_offset = {0, 0, 2, 3, 4, 5, 6};  // positive rate with no sizes to draw
  EXPECT_FALSE(m.valid());
  m = toy(0.5);
  m.theta = 1.5;
  EXPECT_FALSE(m.valid());
}

TEST(QueueReactive, DeterministicForASeedAndGridShape) {
  const auto m = toy(0.5);
  const auto a = tf::qr::simulate(m, 100.0, 500.0, 1.0, 9);
  const auto b = tf::qr::simulate(m, 100.0, 500.0, 1.0, 9);
  ASSERT_EQ(a.grid_mid.size(), 501u);
  EXPECT_EQ(a.grid_mid, b.grid_mid);
  EXPECT_EQ(a.change_times, b.change_times);
  EXPECT_EQ(a.events, a.counts[0] + a.counts[1] + a.counts[2]);
}

// The mid moves only by whole ticks, every move is recorded, and the path
// telescopes: mid(T) - mid(0) = tick * sum(signs).
TEST(QueueReactive, MidMovesByTicksAndTelescopes) {
  const auto m = toy(0.8);
  const auto p = tf::qr::simulate(m, 100.0, 2000.0, 5.0, 4);
  ASSERT_FALSE(p.change_times.empty());
  const double net = std::accumulate(p.change_sign.begin(), p.change_sign.end(), 0.0);
  EXPECT_NEAR(p.grid_mid.back() - p.grid_mid.front(), net * m.tick, 1e-9);
  for (double x : p.grid_mid) {
    const double ticks = (x - 100.0) / m.tick;
    EXPECT_NEAR(ticks, std::round(ticks), 1e-6);
  }
  for (auto q : p.grid_bid_q) EXPECT_GT(q, 0);
}

// More market orders deplete queues faster: price changes become more frequent.
TEST(QueueReactive, MarketOrderRateDrivesVolatility) {
  const auto slow = tf::qr::simulate(toy(0.2), 100.0, 3000.0, 10.0, 1);
  const auto fast = tf::qr::simulate(toy(1.5), 100.0, 3000.0, 10.0, 1);
  EXPECT_GT(fast.change_times.size(), 2 * slow.change_times.size());
}

TEST(QueueReactive, RoleSplitReinitPools) {
  auto m = toy(0.5);
  m.theta = 1.0;
  m.reinit = {5};
  m.reinit_new = {1};
  ASSERT_FALSE(m.valid());  // one pool without the other
  m.reinit_old = {0};
  ASSERT_FALSE(m.valid());  // sizes must be positive
  m.reinit_old = {9};
  ASSERT_TRUE(m.valid());
  auto sym = m;
  sym.reinit_new.clear();
  sym.reinit_old.clear();
  const auto a = tf::qr::simulate(m, 10.0, 20000.0, 1.0, 11);
  const auto b = tf::qr::simulate(sym, 10.0, 20000.0, 1.0, 11);
  // A thin freshly formed queue empties sooner, so the price moves more often and
  // tends to bounce back towards where it came from.
  EXPECT_GT(a.change_times.size(), b.change_times.size());
  double ac = 0.0;
  for (std::size_t i = 1; i < a.change_sign.size(); ++i) ac += a.change_sign[i] * a.change_sign[i - 1];
  EXPECT_LT(ac / static_cast<double>(a.change_sign.size() - 1), -0.05);
}
