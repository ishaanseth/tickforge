#include <gtest/gtest.h>

#include <cmath>
#include <vector>

#include "test_helpers.hpp"
#include "tickforge/backtest.hpp"
#include "tickforge/execution.hpp"
#include "tickforge/replay.hpp"

using tf::BacktestConfig;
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
constexpr tf::Timestamp O = tf::kOpenNs;
constexpr tf::Timestamp ms = 1'000'000;

BacktestConfig sym_cfg() {
  BacktestConfig c;
  c.start_ns = O;
  c.end_ns = O + 10'000 * ms;
  c.policy = tf::Policy::Symmetric;
  c.half_spread = 0.01;  // one cent from a 100.00 mid: joins the touch on both sides
  c.taker_fee = 0.0;
  c.liquidate_at_end = false;
  return c;
}
}  // namespace

// We join the bid behind 300 shares. A 300-share execution of the queue ahead
// must not fill us; the next execution at our price (of an order behind us) does.
TEST(Backtest, QueuePositionIsRespected) {
  std::vector<Event> e = {
      ev(EventType::Add, O - ms, 1, Side::Buy, 999'900, 300),
      ev(EventType::Add, O - ms, 2, Side::Sell, 1'000'100, 300),
      // Decision at O, active at O + 100us. Order 3 arrives later, behind us.
      ev(EventType::Add, O + 500 * ms, 3, Side::Buy, 999'900, 500),
      ev(EventType::Execute, O + 600 * ms, 1, Side::Buy, 0, 300),
      ev(EventType::Execute, O + 700 * ms, 3, Side::Buy, 0, 200),
  };
  auto c = sym_cfg();
  c.end_ns = O + 800 * ms;
  const auto r = tf::run_backtest(e.data(), e.size(), c);
  ASSERT_EQ(r.fills.size(), 1u);
  EXPECT_EQ(r.fills[0].ts, O + 700 * ms);
  EXPECT_EQ(r.fills[0].price, 999'900);
  EXPECT_EQ(r.fills[0].qty, 100);
  EXPECT_EQ(r.fills[0].side, static_cast<std::uint8_t>(Side::Buy));
  EXPECT_EQ(r.final_inventory, 100);
}

TEST(Backtest, LatencyDelaysQuoteActivation) {
  // An execution that lands 50us after the decision cannot touch a quote that
  // needs 100us to arrive.
  std::vector<Event> e = {
      ev(EventType::Add, O - ms, 1, Side::Buy, 999'900, 100),
      ev(EventType::Add, O - ms, 2, Side::Sell, 1'000'100, 100),
      ev(EventType::Add, O + 10'000, 3, Side::Buy, 999'900, 100),
      ev(EventType::Execute, O + 50'000, 1, Side::Buy, 0, 100),
      ev(EventType::Execute, O + 60'000, 3, Side::Buy, 0, 100),
  };
  auto c = sym_cfg();
  c.end_ns = O + 90 * ms;
  c.latency_ns = 100'000;
  EXPECT_TRUE(tf::run_backtest(e.data(), e.size(), c).fills.empty());
  c.latency_ns = 1'000;  // now we are live before order 3 arrives, so 3 is behind us
  const auto r = tf::run_backtest(e.data(), e.size(), c);
  ASSERT_EQ(r.fills.size(), 1u);
  EXPECT_EQ(r.fills[0].ts, O + 60'000);
}

// No look-ahead: changing events after time t must leave every fill and mark
// before t unchanged.
TEST(BacktestInvariant, NoLookAhead) {
  const auto base = tf::generate_synthetic(tftest::default_synth(120.0, 4));
  BacktestConfig c;
  c.start_ns = O;
  c.end_ns = O + 120'000 * ms;
  c.policy = tf::Policy::GLFT;
  c.liquidate_at_end = false;
  const auto r1 = tf::run_backtest(base.data(), base.size(), c);
  ASSERT_GT(r1.fills.size(), 5u);

  const tf::Timestamp cut = O + 60'000 * ms;
  // Different future: regenerate with another seed and splice it after `cut`,
  // dropping events on orders that no longer exist is unnecessary because the
  // replayer counts unknown refs instead of failing.
  const auto other = tf::generate_synthetic(tftest::default_synth(120.0, 999));
  std::vector<Event> mixed;
  for (const auto& e : base)
    if (e.ts < cut) mixed.push_back(e);
  for (auto e : other)
    if (e.ts >= cut) {
      e.id += 10'000'000;  // avoid id clashes with the base stream
      mixed.push_back(e);
    }
  const auto r2 = tf::run_backtest(mixed.data(), mixed.size(), c);
  std::size_t k1 = 0;
  while (k1 < r1.fills.size() && r1.fills[k1].ts < cut) ++k1;
  ASSERT_GE(r2.fills.size(), k1);
  for (std::size_t i = 0; i < k1; ++i) {
    ASSERT_EQ(r1.fills[i].ts, r2.fills[i].ts);
    ASSERT_EQ(r1.fills[i].price, r2.fills[i].price);
    ASSERT_EQ(r1.fills[i].qty, r2.fills[i].qty);
  }
  for (std::size_t i = 0; i < r1.marks.size() && r1.marks[i].ts < cut; ++i) {
    ASSERT_EQ(r1.marks[i].mid, r2.marks[i].mid);
    ASSERT_EQ(r1.marks[i].bid, r2.marks[i].bid);
    ASSERT_EQ(r1.marks[i].ask, r2.marks[i].ask);
  }
}

TEST(BacktestInvariant, AccountingIdentity) {
  // cash + inventory*mid == pnl, and liquidation flattens inventory.
  const auto ev_ = tf::generate_synthetic(tftest::default_synth(120.0, 8));
  BacktestConfig c;
  c.start_ns = O;
  c.end_ns = O + 120'000 * ms;
  c.policy = tf::Policy::AvellanedaStoikov;
  c.maker_rebate = 0.002;
  const auto r = tf::run_backtest(ev_.data(), ev_.size(), c);
  std::int64_t inv = 0, vol = 0;
  double cash = 0;
  for (const auto& f : r.fills) {
    const double px = static_cast<double>(f.price) / tf::kPriceScale;
    const double sgn = f.side == static_cast<std::uint8_t>(Side::Buy) ? 1.0 : -1.0;
    inv += static_cast<std::int64_t>(sgn) * f.qty;
    cash -= sgn * px * static_cast<double>(f.qty);
    vol += f.qty;
    ASSERT_EQ(f.inventory_after, inv);
    // A requote can add one fresh lot on top of a partly filled one, so the
    // hard bound is one lot above the limit.
    ASSERT_LE(std::llabs(inv), (c.max_inventory_lots + 1) * c.order_size);
  }
  EXPECT_EQ(inv, r.final_inventory);
  EXPECT_EQ(vol, r.volume);
  EXPECT_NEAR(r.rebates, c.maker_rebate * static_cast<double>(vol), 1e-6);
  // Liquidation cost already includes the taker fee.
  EXPECT_NEAR(r.cash, cash + r.rebates + static_cast<double>(inv) * r.final_mid - r.liquidation_cost, 1e-6);
  EXPECT_NEAR(r.pnl, r.cash, 1e-6);
}

TEST(Execution, ScheduleWalksDepth) {
  std::vector<Event> e = {
      ev(EventType::Add, O - ms, 1, Side::Buy, 1'000'000, 100),
      ev(EventType::Add, O - ms, 2, Side::Buy, 999'900, 100),
      ev(EventType::Add, O - ms, 3, Side::Sell, 1'000'100, 100),
  };
  const tf::Timestamp t[] = {O};
  const std::int64_t q[] = {150};
  const auto f = tf::run_schedule(e.data(), e.size(), Side::Sell, t, q, 1);
  ASSERT_EQ(f.size(), 1u);
  EXPECT_EQ(f[0].filled, 150);
  EXPECT_NEAR(f[0].avg_price, (100 * 100.0 + 50 * 99.99) / 150, 1e-9);
  EXPECT_NEAR(f[0].mid, 100.005, 1e-9);
  EXPECT_EQ(f[0].levels, 2);
}

// A zero fair-value table makes the micro-price policy identical to GLFT.
TEST(Backtest, MicroPriceWithZeroTableEqualsGlft) {
  const auto ev_ = tf::generate_synthetic(tftest::default_synth(120.0, 12));
  BacktestConfig g;
  g.start_ns = O;
  g.end_ns = O + 120'000 * ms;
  g.policy = tf::Policy::GLFT;
  g.liquidate_at_end = false;
  auto m = g;
  m.policy = tf::Policy::MicroPrice;
  m.imb_bins = 4;
  m.spread_states = 2;
  m.fair_adj.assign(8, 0.0);
  const auto a = tf::run_backtest(ev_.data(), ev_.size(), g);
  const auto b = tf::run_backtest(ev_.data(), ev_.size(), m);
  ASSERT_GT(a.fills.size(), 5u);
  ASSERT_EQ(a.fills.size(), b.fills.size());
  EXPECT_DOUBLE_EQ(a.pnl, b.pnl);
}

// A large positive adjustment with price reading on never quotes the ask, so
// every fill is a buy; a table of the wrong shape is rejected.
TEST(Backtest, MicroPricePriceReadingPullsTheThreatenedSide) {
  const auto ev_ = tf::generate_synthetic(tftest::default_synth(120.0, 12));
  BacktestConfig m;
  m.start_ns = O;
  m.end_ns = O + 120'000 * ms;
  m.policy = tf::Policy::MicroPrice;
  m.liquidate_at_end = false;
  m.max_inventory_lots = 1000;
  m.imb_bins = 2;
  m.spread_states = 1;
  m.fair_adj = {0.02, 0.02};
  m.adverse_threshold = 0.01;
  const auto r = tf::run_backtest(ev_.data(), ev_.size(), m);
  ASSERT_GT(r.fills.size(), 0u);
  for (const auto& f : r.fills) EXPECT_EQ(f.side, static_cast<std::uint8_t>(Side::Buy));
  m.fair_adj = {0.0};
  EXPECT_THROW(tf::run_backtest(ev_.data(), ev_.size(), m), std::invalid_argument);
}
