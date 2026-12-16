"""Order-flow imbalance, micro-price, impact and noise-robust volatility estimators.

Everything here consumes either the clock-grid features from :func:`grid_book`
(one C++ pass over the events) or the replay tape, and every estimator that is
used to make a forecast only looks at data strictly before the forecast time.

References
----------
* Cont, Kukanov & Stoikov (2014), The price impact of order book events.
* Xu, Gould & Howison (2019), Multi-level order-flow imbalance in a limit order book.
* Cont, Cucuringu & Zhang (2023), Cross-impact of order flow imbalance in equity markets.
* Stoikov (2018), The micro-price: a high-frequency estimator of future prices.
* Bouchaud, Gefen, Potters & Wyart (2004); Eisler, Bouchaud & Kockelkoren (2012)
  on the propagator and transient impact.
* Zhang, Mykland & Ait-Sahalia (2005), two-scale realized volatility;
  Barndorff-Nielsen, Hansen, Lunde & Shephard (2008), realized kernels.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import numpy.typing as npt
from scipy import linalg

from . import _core
from ._dtypes import PRICE_SCALE
from .analysis import MarketOrders, MidSeries
from .core import Records, as_events

F64 = npt.NDArray[np.float64]
I64 = npt.NDArray[np.int64]
TICK = 0.01


# ---------------------------------------------------------------------------
# Clock-grid book features
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class GridBook:
    """Book state and flow on a regular clock grid.

    Row i holds the book after every event with ts < ts[i] and the flow of the
    events in [ts[i-1], ts[i]). Prices in $, sizes in shares.
    """

    ts: I64
    bid_px: F64  # (n, L)
    bid_sz: F64
    ask_px: F64
    ask_sz: F64
    ofi: F64  # (n, L) multi-level OFI over the interval ending at ts[i]
    buy_volume: F64
    sell_volume: F64
    buy_trades: F64
    sell_trades: F64
    events: F64

    @property
    def levels(self) -> int:
        return int(self.bid_px.shape[1])

    @property
    def valid(self) -> npt.NDArray[np.bool_]:
        ok: npt.NDArray[np.bool_] = (self.bid_px[:, 0] > 0) & (self.ask_px[:, 0] > self.bid_px[:, 0])
        return ok

    @property
    def mid(self) -> F64:
        m: F64 = np.where(self.valid, (self.bid_px[:, 0] + self.ask_px[:, 0]) / 2, np.nan)
        return m

    @property
    def spread(self) -> F64:
        s: F64 = np.where(self.valid, self.ask_px[:, 0] - self.bid_px[:, 0], np.nan)
        return s

    def imbalance(self, level: int = 0) -> F64:
        """Q_bid / (Q_bid + Q_ask) at one level (0 = best)."""
        b, a = self.bid_sz[:, level], self.ask_sz[:, level]
        tot = b + a
        out: F64 = np.where(tot > 0, b / np.where(tot > 0, tot, 1.0), 0.5)
        return out

    def slice(self, sel: npt.NDArray[np.bool_] | slice) -> GridBook:
        return GridBook(
            ts=self.ts[sel],
            bid_px=self.bid_px[sel],
            bid_sz=self.bid_sz[sel],
            ask_px=self.ask_px[sel],
            ask_sz=self.ask_sz[sel],
            ofi=self.ofi[sel],
            buy_volume=self.buy_volume[sel],
            sell_volume=self.sell_volume[sel],
            buy_trades=self.buy_trades[sel],
            sell_trades=self.sell_trades[sel],
            events=self.events[sel],
        )


def grid_book(events: Records, t0_ns: int, t1_ns: int, step_ns: int, levels: int = 10) -> GridBook:
    """Samples the book every `step_ns` on (t0, t1]; the first row starts at t0 + step."""
    grid = np.arange(t0_ns, t1_ns + 1, step_ns, dtype=np.int64)
    f = _core.grid_features(as_events(events), grid, levels)
    b = f["book"].astype(np.float64)
    L = levels
    gb = GridBook(
        ts=grid,
        bid_px=b[:, :L] / PRICE_SCALE,
        bid_sz=b[:, L : 2 * L],
        ask_px=b[:, 2 * L : 3 * L] / PRICE_SCALE,
        ask_sz=b[:, 3 * L :],
        ofi=np.asarray(f["ofi"], dtype=np.float64),
        buy_volume=np.asarray(f["buy_volume"], dtype=np.float64),
        sell_volume=np.asarray(f["sell_volume"], dtype=np.float64),
        buy_trades=np.asarray(f["buy_trades"], dtype=np.float64),
        sell_trades=np.asarray(f["sell_trades"], dtype=np.float64),
        events=np.asarray(f["events"], dtype=np.float64),
    )
    # Row 0 aggregates everything before t0 (pre-open included); drop it.
    return gb.slice(slice(1, None))


def aggregate(gb: GridBook, k: int) -> GridBook:
    """Coarsens a grid by k: flows are summed, the book is taken at the last row."""
    n = (len(gb.ts) // k) * k
    if n == 0:
        raise ValueError("grid shorter than the aggregation factor")
    last = np.arange(k - 1, n, k)

    def s(x: F64) -> F64:
        out: F64 = x[:n].reshape(n // k, k, *x.shape[1:]).sum(axis=1)
        return out

    return GridBook(
        ts=gb.ts[last],
        bid_px=gb.bid_px[last],
        bid_sz=gb.bid_sz[last],
        ask_px=gb.ask_px[last],
        ask_sz=gb.ask_sz[last],
        ofi=s(gb.ofi),
        buy_volume=s(gb.buy_volume),
        sell_volume=s(gb.sell_volume),
        buy_trades=s(gb.buy_trades),
        sell_trades=s(gb.sell_trades),
        events=s(gb.events),
    )


# ---------------------------------------------------------------------------
# Order-flow imbalance and price impact
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OfiWindowFit:
    start_ns: int
    beta: float  # ticks per share
    r2: float
    mean_depth: float  # average level-1 depth (shares), (Q_bid + Q_ask) / 2
    n: int


def ofi_impact_by_window(gb: GridBook, window_rows: int, tick: float = TICK) -> list[OfiWindowFit]:
    """Cont-Kukanov-Stoikov regression dP = a + beta * OFI_1 + e, one fit per window.

    dP is the change in mid (ticks) over each grid interval and OFI_1 the
    level-1 imbalance over the same interval (contemporaneous impact). CKS
    find beta roughly proportional to 1 / depth; `mean_depth` lets that be checked.
    """
    mid = gb.mid
    dp = np.diff(mid) / tick
    x = gb.ofi[1:, 0]
    depth = (gb.bid_sz[:-1, 0] + gb.ask_sz[:-1, 0]) / 2
    out: list[OfiWindowFit] = []
    for s in range(0, len(dp) - window_rows + 1, window_rows):
        y, xx, d = dp[s : s + window_rows], x[s : s + window_rows], depth[s : s + window_rows]
        ok = np.isfinite(y) & np.isfinite(xx)
        if ok.sum() < 30 or np.var(xx[ok]) == 0:
            continue
        beta, a = np.polyfit(xx[ok], y[ok], 1)
        resid = y[ok] - (a + beta * xx[ok])
        r2 = 1 - resid.var() / y[ok].var() if y[ok].var() > 0 else float("nan")
        out.append(OfiWindowFit(int(gb.ts[s + 1]), float(beta), float(r2), float(np.nanmean(d)), int(ok.sum())))
    return out


@dataclass(frozen=True)
class OfiModel:
    """Linear map from normalised multi-level OFI to the contemporaneous mid change (ticks)."""

    levels: int
    depth_scale: F64  # (L,) average depth per level on the training data
    weights: F64  # (L,) integrated-OFI weights (first principal component, sums to 1)
    coef: F64  # (L,) OLS on all levels
    beta_integrated: float
    beta_level1: float
    intercept_all: float
    intercept_integrated: float
    intercept_level1: float

    def normalised(self, ofi: F64) -> F64:
        out: F64 = ofi[:, : self.levels] / self.depth_scale[None, :]
        return out

    def predict(self, ofi: F64, kind: str = "all") -> F64:
        z = self.normalised(ofi)
        if kind == "all":
            p: F64 = self.intercept_all + z @ self.coef
        elif kind == "integrated":
            p = self.intercept_integrated + self.beta_integrated * (z @ self.weights)
        elif kind == "level1":
            p = self.intercept_level1 + self.beta_level1 * z[:, 0]
        else:
            raise ValueError(kind)
        return p


def _ols(X: F64, y: F64) -> tuple[float, F64]:
    A = np.column_stack([np.ones(len(y)), X])
    sol, *_ = np.linalg.lstsq(A, y, rcond=None)
    return float(sol[0]), np.asarray(sol[1:], dtype=np.float64)


def fit_ofi_model(gb: GridBook, levels: int = 10, tick: float = TICK) -> OfiModel:
    """Fits level-1, integrated (PCA) and full multi-level OFI regressions on one grid.

    Depths are normalised by the average depth per level, as in Xu et al. (2019);
    the integrated OFI is the first principal component of the normalised levels
    (Cont, Cucuringu & Zhang 2023), with weights scaled to sum to one.
    """
    L = min(levels, gb.levels)
    dp = np.diff(gb.mid) / tick
    ofi = gb.ofi[1:, :L]
    depth = np.nanmean((gb.bid_sz[:, :L] + gb.ask_sz[:, :L]) / 2, axis=0)
    depth = np.where(depth > 0, depth, 1.0)
    z = ofi / depth[None, :]
    ok = np.isfinite(dp) & np.all(np.isfinite(z), axis=1)
    y, Z = dp[ok], z[ok]
    cov = np.cov(Z, rowvar=False)
    _, vecs = np.linalg.eigh(cov)
    w = vecs[:, -1]
    w = w / w.sum()
    i_all, coef = _ols(Z, y)
    i_int, b_int = _ols((Z @ w)[:, None], y)
    i_l1, b_l1 = _ols(Z[:, :1], y)
    return OfiModel(
        levels=L,
        depth_scale=depth,
        weights=np.asarray(w, dtype=np.float64),
        coef=coef,
        beta_integrated=float(b_int[0]),
        beta_level1=float(b_l1[0]),
        intercept_all=i_all,
        intercept_integrated=i_int,
        intercept_level1=i_l1,
    )


def r2_score(y: F64, pred: F64) -> float:
    ok = np.isfinite(y) & np.isfinite(pred)
    if ok.sum() < 2:
        return float("nan")
    ss_res = float(np.sum((y[ok] - pred[ok]) ** 2))
    ss_tot = float(np.sum((y[ok] - y[ok].mean()) ** 2))
    return 1 - ss_res / ss_tot if ss_tot > 0 else float("nan")


def ofi_r2(model: OfiModel, gb: GridBook, kind: str, tick: float = TICK) -> float:
    """R^2 of the contemporaneous mid change explained by OFI (in or out of sample)."""
    dp = np.diff(gb.mid) / tick
    return r2_score(dp, model.predict(gb.ofi[1:], kind))


# ---------------------------------------------------------------------------
# Micro-price (Stoikov 2018)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class MicroPrice:
    """Micro-price adjustment table g*(spread, imbalance) in ticks.

    State x = (spread in ticks, level-1 imbalance bucket). With Q the
    transition matrix between states without a mid move, T the one with a move,
    R the distribution of the move K given the state:

        G1 = (I - Q)^{-1} R K,   B = (I - Q)^{-1} T,   g* = sum_{i>=0} B^i G1

    is the expected sum of all future mid moves; micro-price = mid + g* * tick.
    The data are symmetrised (imbalance -> 1 - imbalance, move -> -move) as in
    the paper, so g* is odd in the imbalance.
    """

    n_imb: int
    n_spread: int
    adj_ticks: F64  # (n_spread, n_imb)
    counts: F64  # (n_spread, n_imb) state visits in the training data
    terms_used: int

    def bucket(self, imb: F64) -> npt.NDArray[np.int64]:
        b: npt.NDArray[np.int64] = np.clip((imb * self.n_imb).astype(np.int64), 0, self.n_imb - 1)
        return b

    def adjustment(self, imb: F64, spread: F64, tick: float = TICK) -> F64:
        """g* in $ for each observation; NaN outside the modelled spreads."""
        s = np.rint(spread / tick).astype(np.int64)
        ok = (s >= 1) & (s <= self.n_spread)
        out = np.full(len(imb), np.nan)
        out[ok] = self.adj_ticks[s[ok] - 1, self.bucket(imb[ok])] * tick
        return out

    def table_dollars(self, tick: float = TICK) -> F64:
        """Flattened (spread-major) table for the C++ MicroPrice policy."""
        out: F64 = (self.adj_ticks * tick).ravel()
        return out


def fit_microprice(gb: GridBook, n_imb: int = 10, n_spread: int = 2, tick: float = TICK, terms: int = 8) -> MicroPrice:
    imb = gb.imbalance(0)
    spread = np.rint(gb.spread / tick)
    mid = gb.mid / tick
    s0, s1 = spread[:-1], spread[1:]
    dm = np.rint((mid[1:] - mid[:-1]) * 2) / 2  # half ticks
    ok = np.isfinite(dm) & (s0 >= 1) & (s0 <= n_spread) & (s1 >= 1) & (s1 <= n_spread) & (np.abs(dm) <= 1.0)
    b0 = np.clip((imb[:-1] * n_imb).astype(np.int64), 0, n_imb - 1)[ok]
    b1 = np.clip((imb[1:] * n_imb).astype(np.int64), 0, n_imb - 1)[ok]
    x0 = ((s0[ok] - 1) * n_imb + b0).astype(np.int64)
    x1 = ((s1[ok] - 1) * n_imb + b1).astype(np.int64)
    d = dm[ok]
    # Symmetrise.
    x0s = ((s0[ok] - 1) * n_imb + (n_imb - 1 - b0)).astype(np.int64)
    x1s = ((s1[ok] - 1) * n_imb + (n_imb - 1 - b1)).astype(np.int64)
    X0 = np.concatenate([x0, x0s])
    X1 = np.concatenate([x1, x1s])
    D = np.concatenate([d, -d])
    S = n_spread * n_imb
    K = np.array([-1.0, -0.5, 0.5, 1.0])
    visits = np.bincount(X0, minlength=S).astype(float)
    denom = np.where(visits > 0, visits, 1.0)
    still = D == 0
    Q = np.zeros((S, S))
    np.add.at(Q, (X0[still], X1[still]), 1.0)
    T = np.zeros((S, S))
    np.add.at(T, (X0[~still], X1[~still]), 1.0)
    R = np.zeros((S, len(K)))
    kidx = np.searchsorted(K, D[~still])
    np.add.at(R, (X0[~still], kidx), 1.0)
    Q /= denom[:, None]
    T /= denom[:, None]
    R /= denom[:, None]
    # States never visited: make them absorbing with zero adjustment.
    never = visits == 0
    Q[never] = 0.0
    T[never] = 0.0
    R[never] = 0.0
    inv = np.linalg.inv(np.eye(S) - Q + np.diag(never.astype(float)))
    G1 = inv @ (R @ K)
    B = inv @ T
    g = G1.copy()
    term = G1.copy()
    used = 1
    for _ in range(terms - 1):
        term = B @ term
        g += term
        used += 1
        if np.max(np.abs(term)) < 1e-6:
            break
    return MicroPrice(
        n_imb=n_imb,
        n_spread=n_spread,
        adj_ticks=g.reshape(n_spread, n_imb),
        counts=visits.reshape(n_spread, n_imb),
        terms_used=used,
    )


@dataclass(frozen=True)
class FairValueScore:
    horizon_rows: int
    mse_mid: float  # E[(m_{t+h} - m_t)^2], ticks^2
    mse_weighted: float  # imbalance-weighted mid
    mse_micro: float
    n: int


def score_fair_values(gb: GridBook, mp: MicroPrice, horizons: list[int], tick: float = TICK) -> list[FairValueScore]:
    """Mean squared error of mid, weighted mid and micro-price against the mid h rows later."""
    mid = gb.mid
    imb = gb.imbalance(0)
    spread = gb.spread
    weighted = gb.bid_px[:, 0] * (1 - imb) + gb.ask_px[:, 0] * imb
    micro = mid + mp.adjustment(imb, spread, tick)
    out: list[FairValueScore] = []
    for h in horizons:
        fut = mid[h:]
        cur = slice(0, len(mid) - h)
        ok = np.isfinite(fut) & np.isfinite(micro[cur]) & np.isfinite(weighted[cur])

        def mse(est: F64, fut: F64 = fut, cur: slice = cur, ok: npt.NDArray[np.bool_] = ok) -> float:
            return float(np.mean(((fut - est[cur])[ok] / tick) ** 2))

        out.append(FairValueScore(h, mse(mid), mse(weighted), mse(micro), int(ok.sum())))
    return out


# ---------------------------------------------------------------------------
# Trade signs, response function and propagator
# ---------------------------------------------------------------------------


def sign_autocorrelation(signs: npt.ArrayLike, max_lag: int) -> F64:
    """C(l) = E[e_t e_{t+l}] - E[e]^2 for l = 0..max_lag, via FFT."""
    e = np.asarray(signs, dtype=np.float64)
    e = e - e.mean()
    n = len(e)
    size = 1 << int(np.ceil(np.log2(2 * n)))
    f = np.fft.rfft(e, size)
    ac = np.fft.irfft(f * np.conj(f), size)[: max_lag + 1] / (n - np.arange(max_lag + 1))
    out: F64 = ac.astype(np.float64)
    return out


@dataclass(frozen=True)
class PowerLawFit:
    amplitude: float
    exponent: float  # C(l) ~ amplitude * l^-exponent
    lags: F64


def fit_power_law(lags: F64, values: F64, bins: int = 20) -> PowerLawFit:
    """Least-squares fit of log C = log A - g log l on log-binned averages.

    Averaging inside log-spaced bins before taking logs keeps negative noisy
    values in the estimate (dropping them biases C upward in the tail) and gives
    each decade equal weight instead of letting the dense tail dominate.
    """
    keep = lags > 0
    lags, values = lags[keep], values[keep]
    edges = np.logspace(np.log10(lags.min()), np.log10(lags.max() + 1), bins + 1)
    idx = np.clip(np.searchsorted(edges, lags, side="right") - 1, 0, bins - 1)
    cnt = np.bincount(idx, minlength=bins)
    has = cnt > 0
    lb = np.exp(np.bincount(idx, np.log(lags), minlength=bins)[has] / cnt[has])
    vb = np.bincount(idx, values, minlength=bins)[has] / cnt[has]
    ok = vb > 0
    if ok.sum() < 2:
        return PowerLawFit(float("nan"), float("nan"), lb)
    slope, intercept = np.polyfit(np.log(lb[ok]), np.log(vb[ok]), 1)
    return PowerLawFit(float(np.exp(intercept)), float(-slope), lb[ok])


def response_function(mo: MarketOrders, ms: MidSeries, max_lag: int) -> F64:
    """R(l) = E[e_t (m_{t+l} - m_t)] in trade time, l = 0..max_lag ($).

    m_t is the mid just before trade t, so R(1) already includes the impact of
    trade t itself.
    """
    m = mo.mid_before
    e = mo.side.astype(np.float64)
    out = np.zeros(max_lag + 1)
    for lag in range(1, max_lag + 1):
        d = (m[lag:] - m[:-lag]) * e[:-lag]
        out[lag] = np.nanmean(d)
    return out


@dataclass(frozen=True)
class Propagator:
    """Transient-impact model m_{t+1} - m_t = sum_k g(k) e_{t-k} + noise (trade time).

    G(l) = sum_{k<l} g(k) is the propagator: the impact, l trades later, of one
    market order. Estimated by solving the Toeplitz normal equations
    sum_k g(k) C(|j-k|) = E[r_t e_{t-j}] (Eisler, Bouchaud & Kockelkoren 2012).
    """

    g: F64  # (L,) $ per trade
    G: F64  # (L+1,) cumulative, G[0] = 0
    response_fit: F64  # R(l) implied by (G, C), for checking against the data


def fit_propagator(mo: MarketOrders, max_lag: int) -> Propagator:
    m = mo.mid_before
    e = mo.side.astype(np.float64)
    r = np.diff(m)  # r_t = m_{t+1} - m_t, includes trade t
    e_t = e[:-1]
    ok = np.isfinite(r)
    r = np.where(ok, r, 0.0)
    C = sign_autocorrelation(e, max_lag)
    C = C + e.mean() ** 2  # the regression uses raw (uncentred) moments
    S = np.array([np.mean(r[j:] * e_t[: len(e_t) - j]) for j in range(max_lag)])
    g = linalg.solve_toeplitz(C[:max_lag], S)
    G = np.concatenate([[0.0], np.cumsum(g)])
    # Implied R(l) = sum_{k} g(k) * sum_{s<l} C(|k - s|), using C symmetric.
    Rfit = np.zeros(max_lag + 1)
    for lag in range(1, max_lag + 1):
        s = np.arange(lag)
        idx = np.abs(np.subtract.outer(np.arange(max_lag), s))
        Rfit[lag] = float(np.sum(g[:, None] * C[np.minimum(idx, max_lag)]))
    return Propagator(g=np.asarray(g, dtype=np.float64), G=G, response_fit=Rfit)


# ---------------------------------------------------------------------------
# Noise-robust integrated variance
# ---------------------------------------------------------------------------


def _tick_mids(ms: MidSeries, t0_ns: int, t1_ns: int) -> tuple[I64, F64]:
    sel = (ms.ts >= t0_ns) & (ms.ts < t1_ns) & np.isfinite(ms.mid)
    ts, m = ms.ts[sel], ms.mid[sel]
    keep = np.concatenate([[True], np.diff(m) != 0])  # every mid change once
    return ts[keep], np.log(m[keep])


def signature_plot(ms: MidSeries, t0_ns: int, t1_ns: int, steps_s: list[float]) -> F64:
    """Realised variance of log mid sampled every step (calendar time), per step."""
    out = []
    for s in steps_s:
        grid = np.arange(t0_ns, t1_ns + 1, int(s * 1e9))
        lm = np.log(ms.at(grid))
        r = np.diff(lm[np.isfinite(lm)])
        out.append(float(np.sum(r**2)))
    return np.asarray(out)


@dataclass(frozen=True)
class NoiseRobustVol:
    rv_all: float  # every mid change
    rv_5min: float
    tsrv: float
    realized_kernel: float
    noise_var: float  # omega^2 of log-price noise
    n: int
    bandwidth: int

    def annualised(self, x: float, seconds: float) -> float:
        """Integrated variance over `seconds` -> annualised volatility (252 days x 6.5 h)."""
        return float(np.sqrt(max(x, 0.0) / seconds * 252 * 6.5 * 3600))


def noise_robust_variance(ms: MidSeries, t0_ns: int, t1_ns: int, slow_k: int = 300) -> NoiseRobustVol:
    """Two-scale realised variance and a Parzen realised kernel on tick-by-tick mids."""
    _, lp = _tick_mids(ms, t0_ns, t1_ns)
    r = np.diff(lp)
    n = len(r)
    rv_all = float(np.sum(r**2))
    # TSRV: average of K subsampled sparse RVs minus the bias from the dense one.
    K = slow_k
    rv_k = np.mean([np.sum(np.diff(lp[j::K]) ** 2) for j in range(K)])
    nbar = (n - K + 1) / K
    tsrv = float((rv_k - nbar / n * rv_all) / (1 - nbar / n))
    grid = np.arange(t0_ns, t1_ns + 1, int(300e9))
    l5 = np.log(ms.at(grid))
    rv5 = float(np.sum(np.diff(l5[np.isfinite(l5)]) ** 2))
    omega2 = rv_all / (2 * n)
    # Parzen kernel bandwidth H = c* xi^(4/5) n^(3/5), xi^2 = omega^2 / IV.
    xi2 = omega2 / max(rv5, 1e-18)
    H = max(1, int(np.ceil(3.5134 * xi2 ** (2 / 5) * n ** (3 / 5))))

    def parzen(x: float) -> float:
        if x <= 0.5:
            return 1 - 6 * x**2 + 6 * x**3
        if x <= 1.0:
            return float(2 * (1 - x) ** 3)
        return 0.0

    rk = float(np.sum(r**2))
    for h in range(1, H + 1):
        gamma_h = float(np.sum(r[h:] * r[:-h]))
        rk += 2 * parzen(h / (H + 1)) * gamma_h
    return NoiseRobustVol(rv_all, rv5, tsrv, rk, omega2, n, H)


def score_next_move(gb: GridBook, mp: MicroPrice, max_rows: int = 600, tick: float = TICK) -> FairValueScore:
    """Scores fair values against the mid right after the next mid change (event time).

    This is the quantity the micro-price is built to predict (Stoikov 2018,
    Section 3): a fixed clock horizon mostly measures how often the mid moves.
    Rows whose mid does not change within `max_rows` are dropped.
    """
    mid = gb.mid
    imb = gb.imbalance(0)
    weighted = gb.bid_px[:, 0] * (1 - imb) + gb.ask_px[:, 0] * imb
    micro = mid + mp.adjustment(imb, gb.spread, tick)
    n = len(mid)
    change = np.flatnonzero(np.concatenate([np.diff(mid) != 0, [False]])) + 1  # rows where mid differs from previous
    idx = np.searchsorted(change, np.arange(n), side="right")
    has = idx < len(change)
    nxt = np.where(has, change[np.minimum(idx, len(change) - 1)], -1)
    ok = has & (nxt - np.arange(n) <= max_rows) & np.isfinite(micro) & np.isfinite(weighted)
    ok &= np.isfinite(np.where(nxt >= 0, mid[np.maximum(nxt, 0)], np.nan))
    target = mid[nxt[ok]]

    def mse(est: F64) -> float:
        return float(np.mean(((target - est[ok]) / tick) ** 2))

    return FairValueScore(0, mse(mid), mse(weighted), mse(micro), int(ok.sum()))
