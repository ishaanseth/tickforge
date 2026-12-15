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
