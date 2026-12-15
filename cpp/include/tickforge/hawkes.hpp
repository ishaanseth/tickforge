#pragma once
// Multivariate Hawkes process with exponential kernels.
//
//   lambda_i(t) = mu_i + sum_j sum_{t_k^j < t} alpha_ij * exp(-beta_ij (t - t_k^j))
//
// alpha and beta are D x D row-major: alpha[i*D + j] is the jump in the
// intensity of type i caused by an event of type j. Log-likelihood and its
// exact gradient use the O(N D^2) recursion (Ozaki 1979); simulation uses
// Ogata's (1981) thinning, which is exact for decaying kernels.
#include <cstdint>
#include <vector>

namespace tf::hawkes {

struct Params {
  int dim = 1;
  std::vector<double> mu;     // D
  std::vector<double> alpha;  // D*D
  std::vector<double> beta;   // D*D
  [[nodiscard]] bool valid() const;
};

struct Sample {
  std::vector<double> times;
  std::vector<std::int32_t> marks;
};

// Log-likelihood on [0, T]. `times` must be non-decreasing and in [0, T].
// If `grad` is non-null it receives d(loglik)/d(mu, alpha, beta) in that order
// (size D + 2 D^2).
double loglik(const Params& p, const double* times, const std::int32_t* marks, std::size_t n, double T,
              std::vector<double>* grad = nullptr);

// Reference O(N^2) log-likelihood straight from the definition (tests only).
double loglik_bruteforce(const Params& p, const double* times, const std::int32_t* marks, std::size_t n,
                         double T);

// For event k of type m: Lambda_m(t_k) - Lambda_m(t_prev), with t_prev the
// previous type-m event (or 0). Under a correct model these are i.i.d. Exp(1)
// (time-rescaling theorem).
std::vector<double> compensator_increments(const Params& p, const double* times, const std::int32_t* marks,
                                           std::size_t n);

// Intensity of every type just before each event (n x D, row-major).
std::vector<double> intensities(const Params& p, const double* times, const std::int32_t* marks, std::size_t n);

Sample simulate(const Params& p, double T, std::uint64_t seed);

}  // namespace tf::hawkes
