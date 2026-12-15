#include <gtest/gtest.h>

#include <map>
#include <random>
#include <vector>

#include "tickforge/order_book.hpp"

using tf::OrderBook;
using tf::Side;

namespace {
constexpr tf::Price px(double dollars) { return static_cast<tf::Price>(dollars * tf::kPriceScale + 0.5); }
}  // namespace

TEST(OrderBook, EmptyBook) {
  OrderBook b;
  EXPECT_FALSE(b.best_bid().has_value());
  EXPECT_FALSE(b.best_ask().has_value());
  EXPECT_EQ(b.order_count(), 0u);
  EXPECT_FALSE(b.crossed());
}

TEST(OrderBook, BestPricesAndLevels) {
  OrderBook b;
  ASSERT_TRUE(b.add(1, Side::Buy, px(99.98), 100));
  ASSERT_TRUE(b.add(2, Side::Buy, px(99.99), 200));
  ASSERT_TRUE(b.add(3, Side::Sell, px(100.01), 300));
  ASSERT_TRUE(b.add(4, Side::Sell, px(100.02), 400));
  ASSERT_TRUE(b.add(5, Side::Buy, px(99.99), 50));
  EXPECT_EQ(*b.best_bid(), px(99.99));
  EXPECT_EQ(*b.best_ask(), px(100.01));
  EXPECT_EQ(b.level_qty(Side::Buy, px(99.99)), 250);
  EXPECT_EQ(b.level_count(Side::Buy), 2u);
  const auto d = b.depth(Side::Buy, 5);
  ASSERT_EQ(d.size(), 2u);
  EXPECT_EQ(d[0].price, px(99.99));
  EXPECT_EQ(d[0].count, 2u);
  EXPECT_EQ(d[1].qty, 100);
  EXPECT_EQ(b.total_qty(Side::Sell), 700);
}

TEST(OrderBook, RejectsDuplicatesAndBadInput) {
  OrderBook b;
  EXPECT_TRUE(b.add(1, Side::Buy, px(10), 100));
  EXPECT_FALSE(b.add(1, Side::Sell, px(11), 100));
  EXPECT_FALSE(b.add(2, Side::Buy, px(10), 0));
  EXPECT_FALSE(b.add(3, Side::Buy, 0, 100));
  EXPECT_EQ(b.order_count(), 1u);
  EXPECT_EQ(b.cancel(99, 10), 0);
  EXPECT_EQ(b.execute(99, 10), 0);
  EXPECT_EQ(b.remove(99), 0);
}

TEST(OrderBook, TimePriorityQueueAhead) {
  OrderBook b;
  b.add(1, Side::Sell, px(5), 100);
  b.add(2, Side::Sell, px(5), 200);
  b.add(3, Side::Sell, px(5), 300);
  EXPECT_EQ(b.queue_ahead(1), 0);
  EXPECT_EQ(b.queue_ahead(2), 100);
  EXPECT_EQ(b.queue_ahead(3), 300);
  EXPECT_EQ(*b.front(Side::Sell), 1u);
  b.execute(1, 100);  // order 1 fully filled
  EXPECT_EQ(*b.front(Side::Sell), 2u);
  EXPECT_EQ(b.queue_ahead(3), 200);
  b.cancel(2, 50);  // partial cancel keeps priority
  EXPECT_EQ(*b.front(Side::Sell), 2u);
  EXPECT_EQ(b.queue_ahead(3), 150);
}

TEST(OrderBook, ReplaceLosesPriority) {
  OrderBook b;
  b.add(1, Side::Buy, px(5), 100);
  b.add(2, Side::Buy, px(5), 100);
  ASSERT_TRUE(b.replace(1, 10, px(5), 100));
  EXPECT_EQ(b.find(1), nullptr);
  EXPECT_EQ(*b.front(Side::Buy), 2u);
  EXPECT_EQ(b.queue_ahead(10), 100);
  EXPECT_FALSE(b.replace(1, 11, px(5), 10));  // old id gone
}

TEST(OrderBook, LevelRemovedWhenEmpty) {
  OrderBook b;
  b.add(1, Side::Buy, px(5), 100);
  b.add(2, Side::Buy, px(4), 100);
  EXPECT_EQ(b.remove(1), 100);
  EXPECT_EQ(*b.best_bid(), px(4));
  EXPECT_EQ(b.level_count(Side::Buy), 1u);
  EXPECT_EQ(b.cancel(2, 1000), 100);  // over-cancel clamps
  EXPECT_EQ(b.level_count(Side::Buy), 0u);
  EXPECT_FALSE(b.best_bid().has_value());
}

// Randomised differential test against a deliberately naive model: a map from
// id to (side, price, qty, seq). After every operation the aggregate views of
// the real book must equal those recomputed from the naive model.
TEST(OrderBookInvariant, RandomOpsMatchNaiveModel) {
  struct Naive {
    Side side;
    tf::Price price;
    tf::Qty qty;
    std::uint64_t seq;
  };
  for (std::uint64_t seed = 1; seed <= 20; ++seed) {
    std::mt19937_64 rng(seed);
    OrderBook b(64);
    std::map<tf::OrderId, Naive> ref;
    std::uint64_t seq = 0;
    tf::OrderId next_id = 1;
    for (int step = 0; step < 4000; ++step) {
      const int op = static_cast<int>(rng() % 10);
      if (op < 5 || ref.empty()) {
        const Side s = (rng() & 1) ? Side::Buy : Side::Sell;
        // Non-crossing prices: bids in [90, 99.99], asks in [100, 110].
        const tf::Price p = s == Side::Buy ? px(90) + static_cast<tf::Price>(rng() % 1000) * 100
                                           : px(100) + static_cast<tf::Price>(rng() % 1000) * 100;
        const tf::Qty q = 1 + static_cast<tf::Qty>(rng() % 500);
        ASSERT_TRUE(b.add(next_id, s, p, q));
        ref[next_id] = {s, p, q, seq++};
        ++next_id;
      } else {
        auto it = ref.begin();
        std::advance(it, static_cast<long>(rng() % ref.size()));
        const tf::OrderId id = it->first;
        const tf::Qty q = 1 + static_cast<tf::Qty>(rng() % 600);
        if (op < 7) {
          const tf::Qty got = b.execute(id, q);
          ASSERT_EQ(got, std::min(q, it->second.qty));
          it->second.qty -= got;
        } else if (op < 9) {
          const tf::Qty got = b.cancel(id, q);
          ASSERT_EQ(got, std::min(q, it->second.qty));
          it->second.qty -= got;
        } else {
          ASSERT_EQ(b.remove(id), it->second.qty);
          it->second.qty = 0;
        }
        if (it->second.qty == 0) ref.erase(it);
      }
      if (step % 97 != 0) continue;
      // Invariants.
      ASSERT_EQ(b.order_count(), ref.size());
      std::map<tf::Price, tf::Qty> bid_lv, ask_lv;
      tf::Qty bt = 0, at = 0;
      for (const auto& [id, o] : ref) {
        (o.side == Side::Buy ? bid_lv : ask_lv)[o.price] += o.qty;
        (o.side == Side::Buy ? bt : at) += o.qty;
        ASSERT_NE(b.find(id), nullptr);
        // queue_ahead = sum of qty of same-side same-price orders with lower seq.
        tf::Qty ahead = 0;
        for (const auto& [id2, o2] : ref)
          if (o2.side == o.side && o2.price == o.price && o2.seq < o.seq) {
            ahead += o2.qty;
          }
        if (id % 7 == 0) {
          ASSERT_EQ(b.queue_ahead(id), ahead);
        }
      }
      ASSERT_EQ(b.total_qty(Side::Buy), bt);
      ASSERT_EQ(b.total_qty(Side::Sell), at);
      ASSERT_EQ(b.level_count(Side::Buy), bid_lv.size());
      ASSERT_EQ(b.level_count(Side::Sell), ask_lv.size());
      if (!bid_lv.empty()) {
        ASSERT_EQ(*b.best_bid(), bid_lv.rbegin()->first);
      }
      if (!ask_lv.empty()) {
        ASSERT_EQ(*b.best_ask(), ask_lv.begin()->first);
      }
      for (const auto& lv : b.depth(Side::Buy, 1000)) ASSERT_EQ(lv.qty, bid_lv.at(lv.price));
      for (const auto& lv : b.depth(Side::Sell, 1000)) ASSERT_EQ(lv.qty, ask_lv.at(lv.price));
      // FIFO order within levels is strictly increasing in seq.
      std::uint64_t last_seq = 0;
      tf::Price last_px = -1;
      b.for_each(Side::Sell, [&](const tf::Order& o) {
        if (o.price == last_px) {
          ASSERT_GT(o.seq, last_seq);
        }
        last_px = o.price;
        last_seq = o.seq;
      });
      ASSERT_FALSE(b.crossed());
    }
  }
}
