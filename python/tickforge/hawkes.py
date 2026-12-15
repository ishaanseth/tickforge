"""Maximum-likelihood estimation and goodness-of-fit for exponential Hawkes processes.

The likelihood and its exact gradient run in C++ (O(N D^2) recursion). Parameters
are optimised on a log scale with L-BFGS-B so positivity holds by construction.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np
import numpy.typing as npt
from scipy import optimize, stats

from . import _core
from ._dtypes import ADD, AT_BEST, BUY, CANCEL, DELETE, EXECUTE, EXECUTE_PRICE, REPLACE, REPLACE_IN, REPLACE_OUT
from .flow import CANCEL_ASK, CANCEL_BID, LIMIT_ASK, LIMIT_BID, MARKET_BUY, MARKET_SELL, FlowParams

F64 = npt.NDArray[np.float64]
I32 = npt.NDArray[np.int32]
BetaMode = Literal["shared", "per_target", "full"]


def loglik(p: FlowParams, times: F64, marks: I32, T: float) -> float:
    ll, _ = _core.hawkes_loglik(p.mu, p.alpha.ravel(), p.beta.ravel(), times, marks, T, grad=False)
    return float(ll)


def simulate(p: FlowParams, T: float, seed: int = 1) -> tuple[F64, I32]:
    return _core.hawkes_simulate(p.mu, p.alpha.ravel(), p.beta.ravel(), T, seed)


def compensator_increments(p: FlowParams, times: F64, marks: I32) -> F64:
    return _core.hawkes_compensator_increments(p.mu, p.alpha.ravel(), p.beta.ravel(), times, marks)


@dataclass(frozen=True)
class FitResult:
    params: FlowParams
    loglik: float
    n_events: int
    n_params: int
    converged: bool
    message: str

    @property
    def aic(self) -> float:
        return 2 * self.n_params - 2 * self.loglik


def _unpack(theta: F64, D: int, beta_mode: BetaMode) -> FlowParams:
    mu = np.exp(theta[:D])
    alpha = np.exp(theta[D : D + D * D]).reshape(D, D)
    b = np.exp(theta[D + D * D :])
    if beta_mode == "shared":
        beta = np.full((D, D), b[0])
    elif beta_mode == "per_target":
        beta = np.repeat(b[:, None], D, axis=1)
    else:
        beta = b.reshape(D, D)
    return FlowParams(mu=mu, alpha=alpha, beta=beta)


def _reduce_beta_grad(g: F64, D: int, beta_mode: BetaMode) -> F64:
    gb = g.reshape(D, D)
    if beta_mode == "shared":
        return np.array([gb.sum()])
    if beta_mode == "per_target":
        out: F64 = gb.sum(axis=1)
        return out
    return gb.ravel()


def fit(
    times: F64,
    marks: I32,
    T: float,
    dim: int,
    beta_mode: BetaMode = "shared",
    init: FlowParams | None = None,
    max_iter: int = 500,
) -> FitResult:
    """Fits a D-variate exponential Hawkes process by maximum likelihood on [0, T]."""
    times = np.ascontiguousarray(times, dtype=np.float64)
    marks = np.ascontiguousarray(marks, dtype=np.int32)
    if times.shape != marks.shape:
        raise ValueError("times and marks must have the same length")
    if np.any(np.diff(times) < 0):
        raise ValueError("times must be non-decreasing")
    D = dim
    n_beta = {"shared": 1, "per_target": D, "full": D * D}[beta_mode]
    if init is None:
        counts = np.bincount(marks, minlength=D).astype(float)
        mu0 = np.maximum(counts / T, 1e-3) * 0.5
        # Start with a branching ratio of ~0.25 spread evenly over the row.
        beta0 = np.full(n_beta, 10.0)
        alpha0 = np.full(D * D, 0.25 * 10.0 / D)
        theta0 = np.log(np.concatenate([mu0, alpha0, beta0]))
    else:
        b = {"shared": init.beta[:1, 0], "per_target": init.beta[:, 0], "full": init.beta.ravel()}[beta_mode]
        theta0 = np.log(np.concatenate([init.mu, init.alpha.ravel(), np.asarray(b)]))

    scale = max(len(times), 1)

    def f(theta: F64) -> tuple[float, F64]:
        p = _unpack(theta, D, beta_mode)
        ll, g = _core.hawkes_loglik(p.mu, p.alpha.ravel(), p.beta.ravel(), times, marks, T, grad=True)
        gx = np.concatenate([g[:D], g[D : D + D * D], _reduce_beta_grad(g[D + D * D :], D, beta_mode)])
        x = np.exp(theta)
        return -ll / scale, -(gx * x) / scale  # chain rule for log-parameters

    bounds = [(-12.0, 8.0)] * (D + D * D) + [(-4.0, 9.0)] * n_beta
    res = optimize.minimize(f, theta0, jac=True, method="L-BFGS-B", bounds=bounds, options={"maxiter": max_iter})
    p = _unpack(res.x, D, beta_mode)
    return FitResult(
        params=p,
        loglik=float(-res.fun * scale),
        n_events=len(times),
        n_params=D + D * D + n_beta,
        converged=bool(res.success),
        message=str(res.message),
    )


def fit_poisson(marks: I32, T: float, dim: int) -> tuple[F64, float]:
    """Homogeneous Poisson baseline: rates and log-likelihood."""
    counts = np.bincount(marks, minlength=dim).astype(float)
    rates = counts / T
    with np.errstate(divide="ignore"):
        ll = float(np.sum(counts * np.log(np.where(rates > 0, rates, 1.0))) - rates.sum() * T)
    return rates, ll


@dataclass(frozen=True)
class KSResult:
    statistic: float
    pvalue: float
    n: int


def ks_exponential(increments: F64) -> KSResult:
    """Kolmogorov-Smirnov test of compensator increments against Exp(1)."""
    r = stats.kstest(increments, "expon")
    return KSResult(statistic=float(r.statistic), pvalue=float(r.pvalue), n=len(increments))


def flow_from_tape(
    tape: npt.NDArray[np.void],
    t0_ns: int,
    t1_ns: int,
    top_only: bool = True,
) -> tuple[F64, I32]:
    """Maps replay tape rows inside [t0, t1) to the 6 flow types, in seconds from t0.

    * executions of resting sell (buy) orders are market buys (sells); one
      aggressive order that sweeps several resting orders at the same nanosecond
      counts once;
    * adds / replace-ins are limit orders, cancels / deletes / replace-outs are
      cancels; with `top_only` only those at (or improving) the best price count.
    Remaining same-timestamp ties between different types are broken by adding
    rank * 1e-10 s, which keeps strict ordering without moving any event by
    more than a nanosecond.
    """
    ts = tape["ts"].astype(np.int64)
    sel = (ts >= t0_ns) & (ts < t1_ns)
    rows = tape[sel]
    typ = rows["type"]
    side = rows["side"]
    flags = rows["flags"]
    mark = np.full(len(rows), -1, dtype=np.int32)
    is_exec = (typ == EXECUTE) | (typ == EXECUTE_PRICE)
    mark[is_exec & (side != BUY)] = MARKET_BUY
    mark[is_exec & (side == BUY)] = MARKET_SELL
    is_add = (typ == ADD) | ((typ == REPLACE) & ((flags & REPLACE_IN) != 0))
    is_cxl = (typ == CANCEL) | (typ == DELETE) | ((typ == REPLACE) & ((flags & REPLACE_OUT) != 0))
    at_best = (flags & AT_BEST) != 0 if top_only else np.ones(len(rows), dtype=bool)
    mark[is_add & at_best & (side == BUY)] = LIMIT_BID
    mark[is_add & at_best & (side != BUY)] = LIMIT_ASK
    mark[is_cxl & at_best & (side == BUY)] = CANCEL_BID
    mark[is_cxl & at_best & (side != BUY)] = CANCEL_ASK
    keep = mark >= 0
    t = rows["ts"][keep].astype(np.int64)
    m = mark[keep]
    # Collapse sweeps: identical (ts, market-order type) pairs become one event.
    is_mo = m <= MARKET_SELL
    key = t * 8 + m
    dup = np.zeros(len(m), dtype=bool)
    dup[1:] = (key[1:] == key[:-1]) & is_mo[1:]
    t, m = t[~dup], m[~dup]
    # Tie-break the rest.
    rank = np.zeros(len(t), dtype=np.float64)
    if len(t) > 1:
        same = np.concatenate([[False], t[1:] == t[:-1]])
        grp = np.cumsum(~same)
        first_idx = np.flatnonzero(~same)
        rank = (np.arange(len(t)) - first_idx[grp - 1]).astype(np.float64)
    secs = (t - t0_ns).astype(np.float64) / 1e9 + rank * 1e-10
    return secs, m
