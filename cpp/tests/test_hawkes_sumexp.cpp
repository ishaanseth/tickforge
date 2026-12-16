#include <gtest/gtest.h>

#include <algorithm>
#include <cmath>
#include <numeric>
#include <vector>

#include "tickforge/hawkes.hpp"
#include "tickforge/hawkes_sumexp.hpp"

using tf::hawkes::SumExpParams;

namespace {

SumExpParams two_dim() {
  SumExpParams p;
  p.dim = 2;
  p.betas = {0.5, 5.0, 50.0};
  p.mu = {0.8, 0.5};
  // alpha[(i*D + j)*K + k]
  p.alpha = {0.10, 0.15, 0.10,   // 0 <- 0
             0.05, 0.00, 0.05,   // 0 <- 1
             0.00, 0.10, 0.05,   // 1 <- 0
             0.20, 0.05, 0.10};  // 1 <- 1
  return p;
}

}  // namespace

TEST(HawkesSumExp, RecursionMatchesBruteForce) {
  const auto p = two_dim();
  const auto s = tf::hawkes::sumexp_simulate(p, 60.0, 3);
  ASSERT_GT(s.times.size(), 50u);
  const double fast = tf::hawkes::sumexp_loglik(p, s.times.data(), s.marks.data(), s.times.size(), 60.0);
  const double slow = tf::hawkes::sumexp_loglik_bruteforce(p, s.times.data(), s.marks.data(), s.times.size(), 60.0);
  EXPECT_NEAR(fast, slow, 1e-8 * std::abs(slow));
}

TEST(HawkesSumExp, GradientMatchesFiniteDifferences) {
  auto p = two_dim();
  const auto s = tf::hawkes::sumexp_simulate(p, 40.0, 11);
  std::vector<double> g;
  tf::hawkes::sumexp_loglik(p, s.times.data(), s.marks.data(), s.times.size(), 40.0, &g);
  const std::size_t n_par = p.mu.size() + p.alpha.size();
  ASSERT_EQ(g.size(), n_par);
  auto value = [&](const SumExpParams& q) {
    return tf::hawkes::sumexp_loglik(q, s.times.data(), s.marks.data(), s.times.size(), 40.0);
  };
  for (std::size_t i = 0; i < n_par; ++i) {
    auto hi = p;
    auto lo = p;
    double* hv = i < p.mu.size() ? &hi.mu[i] : &hi.alpha[i - p.mu.size()];
    double* lv = i < p.mu.size() ? &lo.mu[i] : &lo.alpha[i - p.mu.size()];
    const double h = 1e-6;
    *hv += h;
    *lv = std::max(0.0, *lv - h);
    const double fd = (value(hi) - value(lo)) / (*hv - *lv);
    EXPECT_NEAR(g[i], fd, 1e-4 * std::max(1.0, std::abs(fd))) << "parameter " << i;
  }
}

// With one decay on the grid the model is the exponential Hawkes process with
// alpha_exp = alpha * beta; both implementations must agree.
TEST(HawkesSumExp, SingleDecayReducesToExponentialKernel) {
  SumExpParams p;
  p.dim = 2;
  p.betas = {8.0};
  p.mu = {1.0, 0.7};
  p.alpha = {0.3, 0.1, 0.2, 0.25};
  tf::hawkes::Params e;
  e.dim = 2;
  e.mu = p.mu;
  e.alpha = {0.3 * 8.0, 0.1 * 8.0, 0.2 * 8.0, 0.25 * 8.0};
  e.beta.assign(4, 8.0);
  const auto s = tf::hawkes::sumexp_simulate(p, 100.0, 5);
  const double a = tf::hawkes::sumexp_loglik(p, s.times.data(), s.marks.data(), s.times.size(), 100.0);
  const double b = tf::hawkes::loglik(e, s.times.data(), s.marks.data(), s.times.size(), 100.0);
  EXPECT_NEAR(a, b, 1e-8 * std::abs(b));
}

// Event rate matches the stationary rate (I - ||phi||)^{-1} mu, and the
// time-rescaled increments have mean one.
TEST(HawkesSumExp, StationaryRateAndCompensator) {
  const auto p = two_dim();
  const double T = 4000.0;
  const auto s = tf::hawkes::sumexp_simulate(p, T, 21);
  // ||phi|| = [[0.35, 0.10], [0.15, 0.35]]
  const double a = 1 - 0.35, b = -0.10, c = -0.15, d = 1 - 0.35;
  const double det = a * d - b * c;
  const double l0 = (d * p.mu[0] - b * p.mu[1]) / det;
  const double l1 = (-c * p.mu[0] + a * p.mu[1]) / det;
  const auto n0 = static_cast<double>(std::count(s.marks.begin(), s.marks.end(), 0));
  const auto n1 = static_cast<double>(std::count(s.marks.begin(), s.marks.end(), 1));
  EXPECT_NEAR(n0 / T, l0, 0.08 * l0);
  EXPECT_NEAR(n1 / T, l1, 0.08 * l1);
  const auto inc = tf::hawkes::sumexp_compensator_increments(p, s.times.data(), s.marks.data(), s.times.size());
  const double mean = std::accumulate(inc.begin(), inc.end(), 0.0) / static_cast<double>(inc.size());
  EXPECT_NEAR(mean, 1.0, 0.03);
}

TEST(HawkesSumExp, RejectsInvalidParameters) {
  auto p = two_dim();
  p.alpha[0] = -0.1;
  EXPECT_FALSE(p.valid());
  p = two_dim();
  p.betas.push_back(1.0);  // alpha no longer matches D*D*K
  EXPECT_FALSE(p.valid());
}
