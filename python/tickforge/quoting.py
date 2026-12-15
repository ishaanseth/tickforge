"""Optimal market-making quotes (Avellaneda-Stoikov 2008; Gueant-Lehalle-Fernandez-Tapia 2013).

Units: prices in $, time in s, sigma in $/sqrt(s), gamma and k in 1/$, A in 1/s.
Inventory q is measured in lots (the quoted size).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import numpy.typing as npt
from scipy import linalg

from . import _core

F64 = npt.NDArray[np.float64]


def avellaneda_stoikov(q: float, sigma: float, gamma: float, k: float, tau: float) -> tuple[float, float]:
    return _core.quote_as(q, sigma, gamma, k, tau)


def glft_asymptotic(q: float, sigma: float, gamma: float, k: float, A: float) -> tuple[float, float]:
    return _core.quote_glft(q, sigma, gamma, k, A)


@dataclass(frozen=True)
class GLFTExact:
    """Exact GLFT quotes on a bounded inventory grid q in {-Q, ..., Q}.

    With alpha = (k/2) gamma sigma^2 and eta = A (1 + gamma/k)^-(1 + k/gamma),
    let M be tridiagonal with M[q,q] = alpha q^2 and M[q,q+-1] = -eta. Then
    v(t) = exp(-M (T - t)) 1 solves the HJB after the change of variables
    theta = ln(v)/k, and
        delta_b(t, q) = (1/k) ln(v_q / v_{q+1}) + (1/gamma) ln(1 + gamma/k)
        delta_a(t, q) = (1/k) ln(v_q / v_{q-1}) + (1/gamma) ln(1 + gamma/k).
    As T - t -> inf the ratios converge to those of the eigenvector of the
    smallest eigenvalue of M, which gives the stationary quotes.
    """

    sigma: float
    gamma: float
    k: float
    A: float
    Q: int

    @property
    def q(self) -> npt.NDArray[np.int64]:
        return np.arange(-self.Q, self.Q + 1)

    def matrix(self) -> F64:
        a = 0.5 * self.k * self.gamma * self.sigma**2
        eta = self.A * (1 + self.gamma / self.k) ** (-(1 + self.k / self.gamma))
        n = 2 * self.Q + 1
        M = np.diag(a * self.q.astype(float) ** 2)
        idx = np.arange(n - 1)
        M[idx, idx + 1] = -eta
        M[idx + 1, idx] = -eta
        out: F64 = M
        return out

    def _quotes(self, v: F64) -> tuple[F64, F64]:
        c = np.log1p(self.gamma / self.k) / self.gamma
        lv = np.log(v)
        bid = np.full(len(v), np.nan)
        ask = np.full(len(v), np.nan)
        bid[:-1] = (lv[:-1] - lv[1:]) / self.k + c  # can buy unless q = Q
        ask[1:] = (lv[1:] - lv[:-1]) / self.k + c  # can sell unless q = -Q
        return bid, ask

    def quotes(self, tau: float) -> tuple[F64, F64]:
        """(delta_b, delta_a) for every q on the grid with time-to-horizon tau."""
        # exp(-M tau) 1 through the eigendecomposition of the symmetric M, rescaled
        # by exp(w_min tau): quotes depend only on ratios of v, and the rescaling
        # avoids underflow for long horizons.
        w, V = linalg.eigh(self.matrix())
        v = V @ (np.exp(-(w - w.min()) * tau) * (V.T @ np.ones(2 * self.Q + 1)))
        return self._quotes(v)

    def stationary_quotes(self) -> tuple[F64, F64]:
        w, V = linalg.eigh(self.matrix())
        f0 = np.abs(V[:, int(np.argmin(w))])
        return self._quotes(f0)
