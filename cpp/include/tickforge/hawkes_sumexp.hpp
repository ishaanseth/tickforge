#pragma once
// Multivariate Hawkes process whose kernels are mixtures of exponentials on a
// fixed grid of decay rates beta_1..beta_K:
//
//   lambda_i(t) = mu_i + sum_j sum_k alpha_ijk * sum_{t_l^j < t} beta_k exp(-beta_k (t - t_l^j))
//
// Each beta_k exp(-beta_k s) integrates to 1, so alpha_ijk is the expected number
// of type-i events triggered by one type-j event through component k, and the
// branching matrix is ||phi_ij|| = sum_k alpha_ijk. A grid spanning several
// decades (e.g. 1e-1 .. 1e4 per second) approximates the slowly decaying,
// power-law-like kernels reported for order flow (Bacry, Mastromatteo & Muzy 2015),
// which a single exponential cannot.
//
// With the decays fixed, the intensity is linear in (mu, alpha), so the
// log-likelihood is concave and the maximum likelihood estimate on the
// non-negative orthant is unique. The recursion keeps one state per (source
// type, decay), which costs O(N D K) per evaluation.
//
// Parameter layout: mu[D], then alpha[i][j][k] row-major (D*D*K). Events are taken
// in array order: an earlier event with the same timestamp counts as preceding.
#include <cstdint>
#include <vector>

namespace tf::hawkes {

struct SumExpParams {
  int dim = 1;
  std::vector<double> betas;  // K, positive
  std::vector<double> mu;     // D, positive
  std::vector<double> alpha;  // D*D*K, non-negative
  [[nodiscard]] bool valid() const;
  [[nodiscard]] int K() const { return static_cast<int>(betas.size()); }
};

// Log-likelihood on [0, T]; if `grad` is non-null it receives d/d(mu, alpha)
// (size D + D*D*K).
double sumexp_loglik(const SumExpParams& p, const double* times, const std::int32_t* marks, std::size_t n,
                     double T, std::vector<double>* grad = nullptr);

// O(N^2) reference straight from the definition (tests only).
double sumexp_loglik_bruteforce(const SumExpParams& p, const double* times, const std::int32_t* marks,
                                std::size_t n, double T);

// Lambda_m(t_k) - Lambda_m(t_prev) for each event k of type m (time-rescaling).
std::vector<double> sumexp_compensator_increments(const SumExpParams& p, const double* times,
                                                  const std::int32_t* marks, std::size_t n);

// Ogata thinning; exact because every kernel is non-increasing.
struct SumExpSample {
  std::vector<double> times;
  std::vector<std::int32_t> marks;
};
SumExpSample sumexp_simulate(const SumExpParams& p, double T, std::uint64_t seed);

}  // namespace tf::hawkes
