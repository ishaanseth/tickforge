#pragma once
// Closed-form market-making quotes. All quantities are in dollars and seconds:
// sigma in $/sqrt(s), gamma in 1/$, k in 1/$, A in 1/s, tau in s. Offsets are
// distances from the mid price (positive = away from mid).
#include <cstdint>

namespace tf::quoting {

struct Offsets {
  double bid;  // mid - bid
  double ask;  // ask - mid
};

// Avellaneda & Stoikov (2008), finite horizon tau = T - t:
//   r = s - q gamma sigma^2 tau,  delta_a + delta_b = gamma sigma^2 tau + (2/gamma) ln(1 + gamma/k)
// Quotes are symmetric around the reservation price r.
Offsets avellaneda_stoikov(double q, double sigma, double gamma, double k, double tau) noexcept;

// Gueant, Lehalle & Fernandez-Tapia (2013) closed-form asymptotic quotes
// (Gueant 2017, eqs. for the infinite-horizon approximation):
//   delta_b(q) = (1/gamma) ln(1 + gamma/k) + (2q + 1)/2 * omega
//   delta_a(q) = (1/gamma) ln(1 + gamma/k) - (2q - 1)/2 * omega
//   omega = sqrt( sigma^2 gamma / (2 k A) * (1 + gamma/k)^(1 + k/gamma) )
Offsets glft_asymptotic(double q, double sigma, double gamma, double k, double A) noexcept;

// Constant symmetric half-spread (baseline).
Offsets symmetric(double half_spread) noexcept;

}  // namespace tf::quoting
