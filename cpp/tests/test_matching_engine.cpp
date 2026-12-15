#include <gtest/gtest.h>

#include <algorithm>
#include <random>
#include <vector>

#include "tickforge/matching_engine.hpp"

using tf::Fill;
using tf::MatchingEngine;
using tf::Side;

TEST(MatchingEngine, RestsWhenNotCrossing) {
  MatchingEngine m;
  std::vector<Fill> f;
  EXPECT_EQ(m.submit_limit(1, Side::Buy, 1000, 100, f), 100);
  EXPECT_EQ(m.submit_limit(2, Side::Sell, 1100, 100, f), 100);
  EXPECT_TRUE(f.empty());
}

TEST(MatchingEngine, PriceThenTimePriority) {
  MatchingEngine m;
  std::vector<Fill> f;
  m.submit_limit(1, Side::Sell, 1010, 100, f);
  m.submit_limit(2, Side::Sell, 1000, 100, f);
  m.submit_limit(3, Side::Sell, 1000, 100, f);
  // Buy 250 @ 1010: fills 2 then 3 at 1000 (better price first, then time), then 50 of 1.
  EXPECT_EQ(m.submit_limit(9, Side::Buy, 1010, 250, f), 0);
  ASSERT_EQ(f.size(), 3u);
  EXPECT_EQ(f[0].maker, 2u);
  EXPECT_EQ(f[0].price, 1000);
  EXPECT_EQ(f[1].maker, 3u);
  EXPECT_EQ(f[2].maker, 1u);
  EXPECT_EQ(f[2].price, 1010);
  EXPECT_EQ(f[2].qty, 50);
  EXPECT_EQ(m.book().find(1)->qty, 50);
}

TEST(MatchingEngine, RemainderRestsAtLimit) {
  MatchingEngine m;
  std::vector<Fill> f;
  m.submit_limit(1, Side::Sell, 1000, 100, f);
  EXPECT_EQ(m.submit_limit(2, Side::Buy, 1005, 300, f), 200);
  EXPECT_EQ(*m.book().best_bid(), 1005);
  EXPECT_FALSE(m.book().best_ask().has_value());
  EXPECT_FALSE(m.book().crossed());
}

TEST(MatchingEngine, MarketOrderIsIOC) {
  MatchingEngine m;
  std::vector<Fill> f;
  m.submit_limit(1, Side::Buy, 990, 100, f);
  m.submit_limit(2, Side::Buy, 980, 100, f);
  EXPECT_EQ(m.submit_market(3, Side::Sell, 500, f), 200);
  EXPECT_EQ(m.book().order_count(), 0u);
  EXPECT_EQ(m.book().find(3), nullptr);  // nothing rests
}

// Reference engine: a flat vector scanned linearly. Slow, obviously correct.
namespace {
struct RefOrder {
  tf::OrderId id;
  Side side;
  tf::Price price;
  tf::Qty qty;
  std::uint64_t seq;
};
struct RefEngine {
  std::vector<RefOrder> orders;
  std::uint64_t seq = 0;
  tf::Qty submit(tf::OrderId id, Side side, tf::Price price, tf::Qty qty, std::vector<Fill>& fills) {
    while (qty > 0) {
      int best = -1;
      for (int i = 0; i < static_cast<int>(orders.size()); ++i) {
        const auto& o = orders[static_cast<std::size_t>(i)];
        if (o.side == side) continue;
        const bool crosses = side == Side::Buy ? o.price <= price : o.price >= price;
        if (!crosses) continue;
        if (best < 0) { best = i; continue; }
        const auto& b = orders[static_cast<std::size_t>(best)];
        const bool better = side == Side::Buy ? o.price < b.price : o.price > b.price;
        if (better || (o.price == b.price && o.seq < b.seq)) best = i;
      }
      if (best < 0) break;
      auto& o = orders[static_cast<std::size_t>(best)];
      const tf::Qty q = std::min(qty, o.qty);
      fills.push_back({id, o.id, side, o.price, q});
      o.qty -= q;
      qty -= q;
      if (o.qty == 0) orders.erase(orders.begin() + best);
    }
    if (qty > 0) orders.push_back({id, side, price, qty, seq++});
    return qty;
  }
  void cancel(tf::OrderId id, tf::Qty q) {
    for (auto it = orders.begin(); it != orders.end(); ++it)
      if (it->id == id) {
        it->qty -= std::min(q, it->qty);
        if (it->qty == 0) orders.erase(it);
        return;
      }
  }
};
}  // namespace

TEST(MatchingEngineInvariant, DifferentialAgainstReference) {
  for (std::uint64_t seed = 1; seed <= 30; ++seed) {
    std::mt19937_64 rng(seed);
    MatchingEngine m(256);
    RefEngine ref;
    std::vector<tf::OrderId> live;
    tf::Qty submitted = 0, cancelled = 0, traded2 = 0;  // traded2 counts both sides
    for (tf::OrderId id = 1; id <= 3000; ++id) {
      if (!live.empty() && rng() % 4 == 0) {
        const tf::OrderId c = live[rng() % live.size()];
        const tf::Qty q = 1 + static_cast<tf::Qty>(rng() % 300);
        cancelled += m.cancel(c, q);
        ref.cancel(c, q);
      }
      const Side s = (rng() & 1) ? Side::Buy : Side::Sell;
      const tf::Price p = 1000 + static_cast<tf::Price>(rng() % 21) - 10;
      const tf::Qty q = 1 + static_cast<tf::Qty>(rng() % 300);
      std::vector<Fill> f1, f2;
      const tf::Qty r1 = m.submit_limit(id, s, p, q, f1);
      const tf::Qty r2 = ref.submit(id, s, p, q, f2);
      submitted += q;
      ASSERT_EQ(r1, r2) << "seed " << seed << " id " << id;
      ASSERT_EQ(f1.size(), f2.size());
      for (std::size_t i = 0; i < f1.size(); ++i) {
        ASSERT_EQ(f1[i].maker, f2[i].maker);
        ASSERT_EQ(f1[i].price, f2[i].price);
        ASSERT_EQ(f1[i].qty, f2[i].qty);
        // Fills never trade through the taker's limit.
        ASSERT_TRUE(s == Side::Buy ? f1[i].price <= p : f1[i].price >= p);
        traded2 += 2 * f1[i].qty;
      }
      if (r1 > 0) live.push_back(id);
      // Book is never crossed after matching.
      ASSERT_FALSE(m.book().crossed());
    }
    // Share conservation: every fill removes its size from both taker and maker.
    const tf::Qty resting = m.book().total_qty(Side::Buy) + m.book().total_qty(Side::Sell);
    ASSERT_EQ(submitted, resting + traded2 + cancelled);
  }
}
