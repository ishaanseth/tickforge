#include "tickforge/quoting.hpp"

#include <cmath>

namespace tf::quoting {

Offsets avellaneda_stoikov(double q, double sigma, double gamma, double k, double tau) noexcept {
  const double var = sigma * sigma * tau;
  const double reservation_shift = q * gamma * var;  // r = s - shift
  const double spread = gamma * var + (2.0 / gamma) * std::log1p(gamma / k);
  return Offsets{reservation_shift + spread / 2.0, spread / 2.0 - reservation_shift};
}

Offsets glft_asymptotic(double q, double sigma, double gamma, double k, double A) noexcept {
  const double base = std::log1p(gamma / k) / gamma;
  const double omega =
      std::sqrt(sigma * sigma * gamma / (2.0 * k * A) * std::pow(1.0 + gamma / k, 1.0 + k / gamma));
  return Offsets{base + (2.0 * q + 1.0) / 2.0 * omega, base - (2.0 * q - 1.0) / 2.0 * omega};
}

Offsets symmetric(double half_spread) noexcept { return Offsets{half_spread, half_spread}; }

}  // namespace tf::quoting
