#include <gtest/gtest.h>

#include <algorithm>
#include <cmath>
#include <numeric>
#include <random>

#include "test_helpers.hpp"
#include "tickforge/hawkes.hpp"

namespace hk = tf::hawkes;

namespace {
hk::Params two_d() {
  hk::Params p;
  p.dim = 2;
  p.mu = {0.5, 0.8};
  p.alpha = {1.2, 0.4, 0.7, 0.9};
  p.beta = {3.0, 2.0, 4.0, 2.5};
  return p;
}

// Spectral radius of the branching matrix alpha/beta via power iteration.
double branching_radius(const hk::Params& p) {
  const int D = p.dim;
  std::vector<double> v(static_cast<std::size_t>(D), 1.0), w(static_cast<std::size_t>(D));
  double r = 0;
  for (int it = 0; it < 500; ++it) {
    for (int i = 0; i < D; ++i) {
      double s = 0;
      for (int j = 0; j < D; ++j) s += p.alpha[static_cast<std::size_t>(i * D + j)] / p.beta[static_cast<std::size_t>(i * D + j)] * v[static_cast<std::size_t>(j)];
      w[static_cast<std::size_t>(i)] = s;
    }
    r = *std::max_element(w.begin(), w.end());
    for (int i = 0; i < D; ++i) v[static_cast<std::size_t>(i)] = w[static_cast<std::size_t>(i)] / r;
  }
  return r;
}
}  // namespace

TEST(Hawkes, RecursionMatchesBruteForce) {
  const auto p = two_d();
  const auto s = hk::simulate(p, 200.0, 7);
  ASSERT_GT(s.times.size(), 200u);
  const double a = hk::loglik(p, s.times.data(), s.marks.data(), s.times.size(), 200.0);
  const double b = hk::loglik_bruteforce(p, s.times.data(), s.marks.data(), s.times.size(), 200.0);
  EXPECT_NEAR(a, b, 1e-8 * std::abs(b));
}

TEST(Hawkes, GradientMatchesFiniteDifference) {
  const auto p = two_d();
  const auto s = hk::simulate(p, 100.0, 11);
  std::vector<double> g;
  hk::loglik(p, s.times.data(), s.marks.data(), s.times.size(), 100.0, &g);
  ASSERT_EQ(g.size(), 2u + 2u * 4u);
  auto f = [&](const hk::Params& q) { return hk::loglik(q, s.times.data(), s.marks.data(), s.times.size(), 100.0); };
  const double h = 1e-6;
  std::size_t k = 0;
  using Member = std::vector<double> hk::Params::*;
  for (Member vec : {&hk::Params::mu, &hk::Params::alpha, &hk::Params::beta}) {
    for (std::size_t i = 0; i < (p.*vec).size(); ++i, ++k) {
      hk::Params up = p, dn = p;
      (up.*vec)[i] += h;
      (dn.*vec)[i] -= h;
      const double fd = (f(up) - f(dn)) / (2 * h);
      EXPECT_NEAR(g[k], fd, 1e-4 * std::max(1.0, std::abs(fd))) << "param " << k;
    }
  }
}

TEST(Hawkes, MeanRateMatchesStationaryFormula) {
  // E[lambda] = (I - alpha/beta)^-1 mu for a stationary process.
  const auto p = two_d();
  ASSERT_LT(branching_radius(p), 1.0);
  const double T = 20000.0;
  const auto s = hk::simulate(p, T, 3);
  double n0 = 0, n1 = 0;
  for (int m : s.marks) (m == 0 ? n0 : n1) += 1;
  // Solve 2x2 system.
  const double a = 1 - p.alpha[0] / p.beta[0], b = -p.alpha[1] / p.beta[1];
  const double c = -p.alpha[2] / p.beta[2], d = 1 - p.alpha[3] / p.beta[3];
  const double det = a * d - b * c;
  const double l0 = (d * p.mu[0] - b * p.mu[1]) / det;
  const double l1 = (-c * p.mu[0] + a * p.mu[1]) / det;
  EXPECT_NEAR(n0 / T, l0, 0.05 * l0);
  EXPECT_NEAR(n1 / T, l1, 0.05 * l1);
}

TEST(Hawkes, CompensatorIncrementsAreUnitExponential) {
  // Time-rescaling: increments are iid Exp(1) under the true parameters.
  // Kolmogorov-Smirnov statistic against Exp(1); critical value at 1% ~ 1.63/sqrt(n).
  const auto p = two_d();
  const auto s = hk::simulate(p, 3000.0, 5);
  auto inc = hk::compensator_increments(p, s.times.data(), s.marks.data(), s.times.size());
  std::sort(inc.begin(), inc.end());
  const double n = static_cast<double>(inc.size());
  double D = 0;
  for (std::size_t i = 0; i < inc.size(); ++i) {
    const double F = 1 - std::exp(-inc[i]);
    D = std::max({D, F - static_cast<double>(i) / n, static_cast<double>(i + 1) / n - F});
  }
  EXPECT_LT(D, 1.63 / std::sqrt(n));
  const double mean = std::accumulate(inc.begin(), inc.end(), 0.0) / n;
  EXPECT_NEAR(mean, 1.0, 0.05);
  // Under a misspecified (Poisson) model the same test should reject.
  hk::Params pois = p;
  std::fill(pois.alpha.begin(), pois.alpha.end(), 0.0);
  pois.mu = {static_cast<double>(std::count(s.marks.begin(), s.marks.end(), 0)) / 3000.0,
             static_cast<double>(std::count(s.marks.begin(), s.marks.end(), 1)) / 3000.0};
  auto inc2 = hk::compensator_increments(pois, s.times.data(), s.marks.data(), s.times.size());
  std::sort(inc2.begin(), inc2.end());
  double D2 = 0;
  for (std::size_t i = 0; i < inc2.size(); ++i) {
    const double F = 1 - std::exp(-inc2[i]);
    D2 = std::max({D2, F - static_cast<double>(i) / n, static_cast<double>(i + 1) / n - F});
  }
  EXPECT_GT(D2, 1.63 / std::sqrt(n));
}

TEST(Hawkes, SimulationIsDeterministicAndSorted) {
  const auto p = tftest::default_flow();
  ASSERT_TRUE(p.valid());
  ASSERT_LT(branching_radius(p), 1.0);
  const auto a = hk::simulate(p, 50.0, 99);
  const auto b = hk::simulate(p, 50.0, 99);
  ASSERT_EQ(a.times, b.times);
  ASSERT_EQ(a.marks, b.marks);
  ASSERT_TRUE(std::is_sorted(a.times.begin(), a.times.end()));
  for (double t : a.times) {
    ASSERT_GE(t, 0.0);
    ASSERT_LE(t, 50.0);
  }
}

TEST(Hawkes, InvalidParamsRejected) {
  hk::Params p = two_d();
  p.beta[0] = 0.0;
  EXPECT_FALSE(p.valid());
  p = two_d();
  p.mu[1] = -1;
  EXPECT_FALSE(p.valid());
}
