"""Six-type order-flow layout shared by the synthetic market and the Hawkes fits."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

MARKET_BUY, MARKET_SELL, LIMIT_BID, LIMIT_ASK, CANCEL_BID, CANCEL_ASK = range(6)
FLOW_NAMES = ("MO buy", "MO sell", "LO bid", "LO ask", "C bid", "C ask")
DIM = 6

F64 = npt.NDArray[np.float64]


@dataclass(frozen=True)
class FlowParams:
    """Exponential Hawkes parameters; alpha[i, j] = jump in lambda_i caused by type j."""

    mu: F64
    alpha: F64
    beta: F64

    @property
    def dim(self) -> int:
        return int(self.mu.shape[0])

    def branching_matrix(self) -> F64:
        out: F64 = self.alpha / self.beta
        return out

    def spectral_radius(self) -> float:
        return float(np.max(np.abs(np.linalg.eigvals(self.branching_matrix()))))

    def stationary_rates(self) -> F64:
        """E[lambda] = (I - alpha/beta)^-1 mu; only meaningful if spectral_radius() < 1."""
        out: F64 = np.linalg.solve(np.eye(self.dim) - self.branching_matrix(), self.mu)
        return out


def default_flow() -> FlowParams:
    """Documented generator used by tests, CI and benchmarks (mirrors cpp/tests/test_helpers.hpp)."""
    mu = np.array([3.0, 3.0, 10.0, 10.0, 8.0, 8.0])
    alpha = np.zeros((6, 6))
    alpha[MARKET_BUY, MARKET_BUY] = alpha[MARKET_SELL, MARKET_SELL] = 6.0
    alpha[MARKET_BUY, MARKET_SELL] = alpha[MARKET_SELL, MARKET_BUY] = 1.0
    alpha[LIMIT_BID, LIMIT_BID] = alpha[LIMIT_ASK, LIMIT_ASK] = 4.0
    alpha[LIMIT_ASK, MARKET_BUY] = alpha[LIMIT_BID, MARKET_SELL] = 5.0
    alpha[CANCEL_BID, CANCEL_BID] = alpha[CANCEL_ASK, CANCEL_ASK] = 4.0
    alpha[CANCEL_BID, LIMIT_BID] = alpha[CANCEL_ASK, LIMIT_ASK] = 2.0
    beta = np.full((6, 6), 20.0)
    return FlowParams(mu=mu, alpha=alpha, beta=beta)
