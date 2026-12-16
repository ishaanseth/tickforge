"""Almgren-Chriss (2000) optimal liquidation and its efficient frontier.

Continuous-time approximation on a uniform grid of N slices over horizon T:
    x(t) = X sinh(kappa (T - t)) / sinh(kappa T),  kappa = sqrt(lambda sigma^2 / eta),
with linear temporary impact h(v) = epsilon sgn(v) + eta v and permanent impact
g(v) = gamma v. lambda -> 0 recovers TWAP.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

F64 = npt.NDArray[np.float64]


@dataclass(frozen=True)
class ACModel:
    X: float  # shares to sell
    T: float  # horizon, s
    N: int  # number of slices
    sigma: float  # $/sqrt(s)
    eta: float  # temporary impact, $ per (share/s)
    epsilon: float = 0.0  # fixed cost per share ($, e.g. half-spread)
    gamma: float = 0.0  # permanent impact, $ per share

    @property
    def tau(self) -> float:
        return self.T / self.N

    def holdings(self, lam: float) -> F64:
        """Shares still held at t_0 = 0, ..., t_N = T."""
        t = np.linspace(0.0, self.T, self.N + 1)
        if lam <= 0:
            out: F64 = self.X * (1 - t / self.T)
            return out
        kappa = np.sqrt(lam * self.sigma**2 / self.eta)
        # sinh ratio, written to stay finite for large kappa*T.
        num = np.exp(-kappa * t) - np.exp(-kappa * (2 * self.T - t))
        den = 1 - np.exp(-2 * kappa * self.T)
        x: F64 = self.X * num / den
        return x

    def trades(self, lam: float) -> F64:
        """Shares sold in each slice (length N, sums to X)."""
        out: F64 = -np.diff(self.holdings(lam))
        return out

    def expected_cost(self, lam: float) -> float:
        n = self.trades(lam)
        eta_t = self.eta - 0.5 * self.gamma * self.tau
        return float(0.5 * self.gamma * self.X**2 + self.epsilon * np.abs(n).sum() + eta_t / self.tau * (n**2).sum())

    def variance(self, lam: float) -> float:
        x = self.holdings(lam)[1:]
        return float(self.sigma**2 * self.tau * (x**2).sum())

    def frontier(self, lams: npt.ArrayLike) -> tuple[F64, F64]:
        lam_arr = np.asarray(lams, dtype=float)
        e = np.array([self.expected_cost(float(v)) for v in lam_arr])
        s = np.sqrt(np.array([self.variance(float(v)) for v in lam_arr]))
        return e, s


def integer_schedule(trades: F64, lot: int = 100) -> npt.NDArray[np.int64]:
    """Rounds a schedule to whole lots while keeping the exact total."""
    total = round(float(trades.sum()) / lot)
    cum = np.round(np.cumsum(trades) / lot).astype(np.int64)
    cum[-1] = total
    out: npt.NDArray[np.int64] = np.diff(np.concatenate([[0], cum])) * lot
    return out


# ---------------------------------------------------------------------------
# Transient impact (Obizhaeva-Wang, Alfonsi-Schied, Gatheral)
# ---------------------------------------------------------------------------
#
# A trade of v shares at time s moves the price at t >= s by v * G(t - s). For a
# schedule v_1..v_N executed at t_1..t_N, each trade pays the impact left by the
# earlier ones and half of its own, so the expected cost over the arrival price is
#     C(v) = 1/2 v' Gamma v,   Gamma_ij = G(|t_i - t_j|).
# Gatheral (2010) shows a decay kernel admits no price manipulation when Gamma is
# positive definite; convex decreasing kernels satisfy this (Alfonsi, Schied &
# Slynko 2012). The cost-minimising schedule selling X is then
#     v* = X Gamma^{-1} 1 / (1' Gamma^{-1} 1).
# For an exponential kernel (Obizhaeva & Wang 2013) v* puts blocks at both ends
# and trades evenly in between; a power-law kernel front- and back-loads less.


@dataclass(frozen=True)
class DecayKernel:
    kind: str  # "exponential" or "power"
    G0: float  # $ per share at lag 0
    scale_s: float  # exponential: 1/rho; power: tau0
    exponent: float = 0.0  # power only: G(t) = G0 (1 + t/tau0)^-exponent

    def __call__(self, tau: npt.ArrayLike) -> F64:
        t = np.abs(np.asarray(tau, dtype=np.float64))
        if self.kind == "exponential":
            out: F64 = self.G0 * np.exp(-t / self.scale_s)
        elif self.kind == "power":
            out = self.G0 * (1.0 + t / self.scale_s) ** (-self.exponent)
        else:
            raise ValueError(self.kind)
        return out


def fit_decay_kernel(lags_s: npt.ArrayLike, G: npt.ArrayLike, kind: str, tau0_s: float | None = None) -> DecayKernel:
    """Least-squares fit of log G on the lags (exponential) or log(1 + lag/tau0) (power).

    For the power law tau0 defaults to the smallest positive lag, so the fit
    stays a linear regression.
    """
    lag = np.asarray(lags_s, dtype=np.float64)
    g = np.asarray(G, dtype=np.float64)
    ok = (g > 0) & np.isfinite(g) & (lag >= 0)
    lag, g = lag[ok], g[ok]
    if kind == "exponential":
        slope, icpt = np.polyfit(lag, np.log(g), 1)
        return DecayKernel("exponential", float(np.exp(icpt)), float(-1.0 / min(slope, -1e-12)))
    tau0 = float(tau0_s if tau0_s is not None else lag[lag > 0].min())
    slope, icpt = np.polyfit(np.log1p(lag / tau0), np.log(g), 1)
    return DecayKernel("power", float(np.exp(icpt)), tau0, float(max(-slope, 0.0)))


def impact_matrix(kernel: DecayKernel, times_s: npt.ArrayLike) -> F64:
    t = np.asarray(times_s, dtype=np.float64)
    out: F64 = kernel(np.subtract.outer(t, t))
    return out


@dataclass(frozen=True)
class TransientSchedule:
    times_s: F64
    trades: F64  # shares per slice, sums to X
    cost: float  # $ under the kernel it was optimised for
    min_eigenvalue: float  # of Gamma; > 0 means no price manipulation on this grid


def transient_cost(kernel: DecayKernel, times_s: npt.ArrayLike, trades: npt.ArrayLike) -> float:
    v = np.asarray(trades, dtype=np.float64)
    return float(0.5 * v @ impact_matrix(kernel, times_s) @ v)


def optimal_transient_schedule(kernel: DecayKernel, X: float, times_s: npt.ArrayLike) -> TransientSchedule:
    t = np.asarray(times_s, dtype=np.float64)
    gam = impact_matrix(kernel, t)
    lam_min = float(np.linalg.eigvalsh(gam).min())
    if lam_min <= 0:
        raise ValueError(f"impact matrix is not positive definite (min eigenvalue {lam_min:.3g})")
    w = np.linalg.solve(gam, np.ones(len(t)))
    v = X * w / w.sum()
    return TransientSchedule(t, v, float(0.5 * v @ gam @ v), lam_min)
