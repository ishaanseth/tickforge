#include "tickforge/hawkes.hpp"

#include <cmath>
#include <limits>
#include <random>
#include <stdexcept>

namespace tf::hawkes {

bool Params::valid() const {
  const auto d = static_cast<std::size_t>(dim);
  if (dim < 1 || mu.size() != d || alpha.size() != d * d || beta.size() != d * d) return false;
  for (double m : mu) {
    if (!(m > 0.0)) return false;
  }
  for (std::size_t k = 0; k < d * d; ++k) {
    if (!(alpha[k] >= 0.0) || !(beta[k] > 0.0)) return false;
  }
  return true;
}

double loglik(const Params& p, const double* times, const std::int32_t* marks, std::size_t n, double T,
              std::vector<double>* grad) {
  if (!p.valid()) throw std::invalid_argument("invalid Hawkes parameters");
  const auto D = static_cast<std::size_t>(p.dim);
  std::vector<double> S(D * D, 0.0);   // S_ij = sum_k exp(-beta_ij (t - t_k^j))
  std::vector<double> Dv(D * D, 0.0);  // Dv_ij = sum_k (t - t_k^j) exp(-beta_ij (t - t_k^j))
  std::vector<double> count(D, 0.0);
  const bool want_grad = grad != nullptr;
  if (want_grad) grad->assign(D + 2 * D * D, 0.0);
  double* gmu = want_grad ? grad->data() : nullptr;
  double* galpha = want_grad ? grad->data() + D : nullptr;
  double* gbeta = want_grad ? grad->data() + D + D * D : nullptr;

  double ll = 0.0;
  double t_prev = 0.0;
  for (std::size_t k = 0; k < n; ++k) {
    const double t = times[k];
    const auto m = static_cast<std::size_t>(marks[k]);
    if (m >= D) throw std::out_of_range("mark out of range");
    const double dt = t - t_prev;
    if (dt > 0.0) {
      for (std::size_t q = 0; q < D * D; ++q) {
        const double e = std::exp(-p.beta[q] * dt);
        if (want_grad) Dv[q] = e * (Dv[q] + dt * S[q]);
        S[q] *= e;
      }
    }
    double lam = p.mu[m];
    for (std::size_t j = 0; j < D; ++j) lam += p.alpha[m * D + j] * S[m * D + j];
    if (!(lam > 0.0)) return -std::numeric_limits<double>::infinity();
    ll += std::log(lam);
    if (want_grad) {
      const double inv = 1.0 / lam;
      gmu[m] += inv;
      for (std::size_t j = 0; j < D; ++j) {
        galpha[m * D + j] += S[m * D + j] * inv;
        gbeta[m * D + j] -= p.alpha[m * D + j] * Dv[m * D + j] * inv;
      }
    }
    for (std::size_t i = 0; i < D; ++i) S[i * D + m] += 1.0;
    count[m] += 1.0;
    t_prev = t;
  }
  // Compensator on [0, T].
  const double dt = T - t_prev;
  for (std::size_t q = 0; q < D * D; ++q) {
    const double e = std::exp(-p.beta[q] * dt);
    if (want_grad) Dv[q] = e * (Dv[q] + dt * S[q]);
    S[q] *= e;
  }
  for (std::size_t i = 0; i < D; ++i) {
    ll -= p.mu[i] * T;
    if (want_grad) gmu[i] -= T;
    for (std::size_t j = 0; j < D; ++j) {
      const std::size_t q = i * D + j;
      const double b = p.beta[q];
      const double mass = count[j] - S[q];  // sum_k (1 - exp(-b (T - t_k)))
      ll -= p.alpha[q] / b * mass;
      if (want_grad) {
        galpha[q] -= mass / b;
        gbeta[q] -= p.alpha[q] * (Dv[q] / b - mass / (b * b));
      }
    }
  }
  return ll;
}

double loglik_bruteforce(const Params& p, const double* times, const std::int32_t* marks, std::size_t n,
                         double T) {
  const auto D = static_cast<std::size_t>(p.dim);
  double ll = 0.0;
  for (std::size_t k = 0; k < n; ++k) {
    const auto m = static_cast<std::size_t>(marks[k]);
    double lam = p.mu[m];
    for (std::size_t l = 0; l < k; ++l) {
      if (times[l] < times[k]) {
        const auto j = static_cast<std::size_t>(marks[l]);
        lam += p.alpha[m * D + j] * std::exp(-p.beta[m * D + j] * (times[k] - times[l]));
      }
    }
    ll += std::log(lam);
  }
  for (std::size_t i = 0; i < D; ++i) {
    ll -= p.mu[i] * T;
    for (std::size_t l = 0; l < n; ++l) {
      const auto j = static_cast<std::size_t>(marks[l]);
      const double b = p.beta[i * D + j];
      ll -= p.alpha[i * D + j] / b * (1.0 - std::exp(-b * (T - times[l])));
    }
  }
  return ll;
}

namespace {

// Shared state walker: calls fn(k, m, S, count) just before event k is added.
template <class Fn>
void walk(const Params& p, const double* times, const std::int32_t* marks, std::size_t n, Fn&& fn) {
  const auto D = static_cast<std::size_t>(p.dim);
  std::vector<double> S(D * D, 0.0);
  std::vector<double> count(D, 0.0);
  double t_prev = 0.0;
  for (std::size_t k = 0; k < n; ++k) {
    const double dt = times[k] - t_prev;
    if (dt > 0.0) {
      for (std::size_t q = 0; q < D * D; ++q) S[q] *= std::exp(-p.beta[q] * dt);
    }
    const auto m = static_cast<std::size_t>(marks[k]);
    fn(k, m, S, count);
    for (std::size_t i = 0; i < D; ++i) S[i * D + m] += 1.0;
    count[m] += 1.0;
    t_prev = times[k];
  }
}

}  // namespace

std::vector<double> compensator_increments(const Params& p, const double* times, const std::int32_t* marks,
                                           std::size_t n) {
  if (!p.valid()) throw std::invalid_argument("invalid Hawkes parameters");
  const auto D = static_cast<std::size_t>(p.dim);
  std::vector<double> out(n, 0.0);
  std::vector<double> last(D, 0.0);  // Lambda_m at the previous type-m event
  walk(p, times, marks, n, [&](std::size_t k, std::size_t m, const std::vector<double>& S,
                               const std::vector<double>& count) {
    // Lambda_m(t) = mu_m t + sum_j alpha_mj / beta_mj * (N_j(t-) - S_mj(t))
    double lam_int = p.mu[m] * times[k];
    for (std::size_t j = 0; j < D; ++j) {
      lam_int += p.alpha[m * D + j] / p.beta[m * D + j] * (count[j] - S[m * D + j]);
    }
    out[k] = lam_int - last[m];
    last[m] = lam_int;
  });
  return out;
}

std::vector<double> intensities(const Params& p, const double* times, const std::int32_t* marks, std::size_t n) {
  const auto D = static_cast<std::size_t>(p.dim);
  std::vector<double> out(n * D, 0.0);
  walk(p, times, marks, n, [&](std::size_t k, std::size_t, const std::vector<double>& S, const std::vector<double>&) {
    for (std::size_t i = 0; i < D; ++i) {
      double lam = p.mu[i];
      for (std::size_t j = 0; j < D; ++j) lam += p.alpha[i * D + j] * S[i * D + j];
      out[k * D + i] = lam;
    }
  });
  return out;
}

Sample simulate(const Params& p, double T, std::uint64_t seed) {
  if (!p.valid()) throw std::invalid_argument("invalid Hawkes parameters");
  const auto D = static_cast<std::size_t>(p.dim);
  std::mt19937_64 rng(seed);
  std::uniform_real_distribution<double> unif(0.0, 1.0);
  std::vector<double> S(D * D, 0.0);
  std::vector<double> lam(D, 0.0);
  Sample out;
  double t = 0.0;
  auto total_intensity = [&]() {
    double tot = 0.0;
    for (std::size_t i = 0; i < D; ++i) {
      double l = p.mu[i];
      for (std::size_t j = 0; j < D; ++j) l += p.alpha[i * D + j] * S[i * D + j];
      lam[i] = l;
      tot += l;
    }
    return tot;
  };
  while (true) {
    // Intensities only decay between events, so the current total is an upper bound.
    const double bound = total_intensity();
    const double w = -std::log(1.0 - unif(rng)) / bound;
    const double t_new = t + w;
    if (t_new > T) break;
    for (std::size_t q = 0; q < D * D; ++q) S[q] *= std::exp(-p.beta[q] * w);
    t = t_new;
    const double tot = total_intensity();
    const double u = unif(rng) * bound;
    if (u > tot) continue;  // thinned
    double acc = 0.0;
    std::size_t m = D - 1;
    for (std::size_t i = 0; i < D; ++i) {
      acc += lam[i];
      if (u <= acc) {
        m = i;
        break;
      }
    }
    out.times.push_back(t);
    out.marks.push_back(static_cast<std::int32_t>(m));
    for (std::size_t i = 0; i < D; ++i) S[i * D + m] += 1.0;
  }
  return out;
}

}  // namespace tf::hawkes
