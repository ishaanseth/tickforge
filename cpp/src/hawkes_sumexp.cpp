#include "tickforge/hawkes_sumexp.hpp"

#include <cmath>
#include <limits>
#include <random>
#include <stdexcept>

namespace tf::hawkes {

bool SumExpParams::valid() const {
  const auto d = static_cast<std::size_t>(dim);
  const auto k = betas.size();
  if (dim < 1 || k == 0 || mu.size() != d || alpha.size() != d * d * k) return false;
  for (double b : betas) {
    if (!(b > 0.0)) return false;
  }
  for (double m : mu) {
    if (!(m > 0.0)) return false;
  }
  for (double a : alpha) {
    if (!(a >= 0.0)) return false;
  }
  return true;
}

namespace {

// R[j*K + k] = sum_{t_l^j < t} beta_k exp(-beta_k (t - t_l^j)); decays between events.
void decay(std::vector<double>& R, const std::vector<double>& betas, std::size_t D, double dt) {
  if (!(dt > 0.0)) return;
  const std::size_t K = betas.size();
  for (std::size_t k = 0; k < K; ++k) {
    const double e = std::exp(-betas[k] * dt);
    for (std::size_t j = 0; j < D; ++j) R[j * K + k] *= e;
  }
}

double intensity(const SumExpParams& p, const std::vector<double>& R, std::size_t i) {
  const auto D = static_cast<std::size_t>(p.dim);
  const std::size_t K = p.betas.size();
  double lam = p.mu[i];
  const double* a = p.alpha.data() + i * D * K;
  for (std::size_t q = 0; q < D * K; ++q) lam += a[q] * R[q];
  return lam;
}

}  // namespace

double sumexp_loglik(const SumExpParams& p, const double* times, const std::int32_t* marks, std::size_t n,
                     double T, std::vector<double>* grad) {
  if (!p.valid()) throw std::invalid_argument("invalid sum-of-exponentials Hawkes parameters");
  const auto D = static_cast<std::size_t>(p.dim);
  const std::size_t K = p.betas.size();
  std::vector<double> R(D * K, 0.0);
  std::vector<double> mass(D * K, 0.0);  // sum_l (1 - exp(-beta_k (T - t_l^j)))
  std::vector<double> count(D, 0.0);
  const bool want_grad = grad != nullptr;
  if (want_grad) grad->assign(D + D * D * K, 0.0);
  double* gmu = want_grad ? grad->data() : nullptr;
  double* galpha = want_grad ? grad->data() + D : nullptr;

  double ll = 0.0;
  double t_prev = 0.0;
  for (std::size_t l = 0; l < n; ++l) {
    const double t = times[l];
    const auto m = static_cast<std::size_t>(marks[l]);
    if (m >= D) throw std::out_of_range("mark out of range");
    decay(R, p.betas, D, t - t_prev);
    const double lam = intensity(p, R, m);
    if (!(lam > 0.0)) return -std::numeric_limits<double>::infinity();
    ll += std::log(lam);
    if (want_grad) {
      const double inv = 1.0 / lam;
      gmu[m] += inv;
      double* ga = galpha + m * D * K;
      for (std::size_t q = 0; q < D * K; ++q) ga[q] += R[q] * inv;
    }
    for (std::size_t k = 0; k < K; ++k) {
      R[m * K + k] += p.betas[k];
      mass[m * K + k] += 1.0 - std::exp(-p.betas[k] * (T - t));
    }
    count[m] += 1.0;
    t_prev = t;
  }
  for (std::size_t i = 0; i < D; ++i) {
    ll -= p.mu[i] * T;
    if (want_grad) gmu[i] -= T;
    const double* a = p.alpha.data() + i * D * K;
    for (std::size_t q = 0; q < D * K; ++q) {
      ll -= a[q] * mass[q];
      if (want_grad) galpha[i * D * K + q] -= mass[q];
    }
  }
  return ll;
}

double sumexp_loglik_bruteforce(const SumExpParams& p, const double* times, const std::int32_t* marks,
                                std::size_t n, double T) {
  const auto D = static_cast<std::size_t>(p.dim);
  const std::size_t K = p.betas.size();
  double ll = 0.0;
  for (std::size_t l = 0; l < n; ++l) {
    const auto i = static_cast<std::size_t>(marks[l]);
    double lam = p.mu[i];
    for (std::size_t r = 0; r < l; ++r) {  // earlier events at the same timestamp count, as in the recursion
      const auto j = static_cast<std::size_t>(marks[r]);
      for (std::size_t k = 0; k < K; ++k) {
        lam += p.alpha[(i * D + j) * K + k] * p.betas[k] * std::exp(-p.betas[k] * (times[l] - times[r]));
      }
    }
    ll += std::log(lam);
  }
  for (std::size_t i = 0; i < D; ++i) {
    ll -= p.mu[i] * T;
    for (std::size_t r = 0; r < n; ++r) {
      const auto j = static_cast<std::size_t>(marks[r]);
      for (std::size_t k = 0; k < K; ++k) {
        ll -= p.alpha[(i * D + j) * K + k] * (1.0 - std::exp(-p.betas[k] * (T - times[r])));
      }
    }
  }
  return ll;
}

std::vector<double> sumexp_compensator_increments(const SumExpParams& p, const double* times,
                                                  const std::int32_t* marks, std::size_t n) {
  if (!p.valid()) throw std::invalid_argument("invalid sum-of-exponentials Hawkes parameters");
  const auto D = static_cast<std::size_t>(p.dim);
  const std::size_t K = p.betas.size();
  // Lambda_i(t) = mu_i t + sum_{j,k} alpha_ijk * sum_{t_l^j < t} (1 - exp(-beta_k (t - t_l^j)))
  //            = mu_i t + sum_{j,k} alpha_ijk * (N_j(t) - R_jk(t) / beta_k).
  std::vector<double> R(D * K, 0.0);
  std::vector<double> cnt(D, 0.0);
  std::vector<double> last(D, 0.0);  // Lambda_i at the previous type-i event
  std::vector<double> out;
  out.reserve(n);
  double t_prev = 0.0;
  for (std::size_t l = 0; l < n; ++l) {
    const double t = times[l];
    const auto m = static_cast<std::size_t>(marks[l]);
    decay(R, p.betas, D, t - t_prev);
    double Lam = p.mu[m] * t;
    const double* a = p.alpha.data() + m * D * K;
    for (std::size_t j = 0; j < D; ++j) {
      for (std::size_t k = 0; k < K; ++k) Lam += a[j * K + k] * (cnt[j] - R[j * K + k] / p.betas[k]);
    }
    out.push_back(Lam - last[m]);
    last[m] = Lam;
    for (std::size_t k = 0; k < K; ++k) R[m * K + k] += p.betas[k];
    cnt[m] += 1.0;
    t_prev = t;
  }
  return out;
}

SumExpSample sumexp_simulate(const SumExpParams& p, double T, std::uint64_t seed) {
  if (!p.valid()) throw std::invalid_argument("invalid sum-of-exponentials Hawkes parameters");
  const auto D = static_cast<std::size_t>(p.dim);
  const std::size_t K = p.betas.size();
  std::mt19937_64 rng(seed);
  std::uniform_real_distribution<double> unif(0.0, 1.0);
  std::vector<double> R(D * K, 0.0);
  std::vector<double> lam(D, 0.0);
  SumExpSample out;
  double t = 0.0;
  auto total = [&]() {
    double tot = 0.0;
    for (std::size_t i = 0; i < D; ++i) {
      lam[i] = intensity(p, R, i);
      tot += lam[i];
    }
    return tot;
  };
  while (true) {
    const double bound = total();
    const double w = -std::log(1.0 - unif(rng)) / bound;
    if (t + w > T) break;
    decay(R, p.betas, D, w);
    t += w;
    const double tot = total();
    const double u = unif(rng) * bound;
    if (u > tot) continue;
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
    for (std::size_t k = 0; k < K; ++k) R[m * K + k] += p.betas[k];
  }
  return out;
}

}  // namespace tf::hawkes
