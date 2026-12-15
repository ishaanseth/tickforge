#include <gtest/gtest.h>

#include <cmath>

#include "tickforge/quoting.hpp"

namespace q = tf::quoting;

TEST(Quoting, AvellanedaStoikovSpreadFormula) {
  const double s = 0.02, g = 0.5, k = 50, tau = 60;
  const auto o = q::avellaneda_stoikov(0, s, g, k, tau);
  const double spread = g * s * s * tau + 2 / g * std::log1p(g / k);
  EXPECT_NEAR(o.bid + o.ask, spread, 1e-12);
  EXPECT_NEAR(o.bid, o.ask, 1e-12);  // flat inventory: symmetric
}

TEST(Quoting, AvellanedaStoikovSkewsAgainstInventory) {
  const auto lng = q::avellaneda_stoikov(3, 0.02, 0.5, 50, 60);
  const auto sht = q::avellaneda_stoikov(-3, 0.02, 0.5, 50, 60);
  EXPECT_GT(lng.bid, lng.ask);  // long: bid further away, ask closer
  EXPECT_NEAR(lng.bid, sht.ask, 1e-12);
  EXPECT_NEAR(lng.ask, sht.bid, 1e-12);
  // Spread is independent of inventory.
  EXPECT_NEAR(lng.bid + lng.ask, sht.bid + sht.ask, 1e-12);
}

TEST(Quoting, GlftSymmetryAndSpread) {
  const double s = 0.02, g = 0.1, k = 100, A = 2;
  for (int i = -5; i <= 5; ++i) {
    const auto a = q::glft_asymptotic(i, s, g, k, A);
    const auto b = q::glft_asymptotic(-i, s, g, k, A);
    EXPECT_NEAR(a.bid, b.ask, 1e-12);  // delta_b(q) = delta_a(-q)
    const double omega = std::sqrt(s * s * g / (2 * k * A) * std::pow(1 + g / k, 1 + k / g));
    EXPECT_NEAR(a.bid + a.ask, 2 / g * std::log1p(g / k) + omega, 1e-12);
  }
}

TEST(Quoting, GlftTendsToRiskNeutralLimit) {
  // As gamma -> 0 the half-spread -> 1/k and the skew vanishes.
  const auto o = q::glft_asymptotic(0, 0.02, 1e-7, 100, 1);
  EXPECT_NEAR(o.bid, 1.0 / 100, 1e-4);
}
