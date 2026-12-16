"""Fill-time survival analysis for limit orders posted at the best price.

An order added at the touch ends in one of three ways: its first execution
(a fill), a delete or a replace (the order leaves the queue), or the end of the
observation window. Treating cancellations as independent censoring and using
Kaplan-Meier answers "how long until a fill if nobody ever cancelled", which is
not a quantity a market maker can observe: traders cancel precisely when a fill
has become unlikely or toxic, so the censoring is informative and KM overstates
fill probabilities. The Aalen-Johansen cumulative incidence functions for the
two competing risks (fill, cancel) are the observable quantities, and both are
reported here side by side.

References: Kaplan & Meier (1958); Aalen & Johansen (1978); Lo, MacKinlay &
Zhang (2002) on econometric models of limit-order executions.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import numpy.typing as npt

from ._dtypes import ADD, AT_BEST, DELETE, EXECUTE, EXECUTE_PRICE, REGULAR, REPLACE, REPLACE_OUT, UNKNOWN_REF
from .core import Records

F64 = npt.NDArray[np.float64]
I64 = npt.NDArray[np.int64]

CENSORED, FILL, CANCEL = 0, 1, 2


@dataclass(frozen=True)
class Lifetimes:
    """One row per limit order added at the best price."""

    duration_s: F64
    outcome: npt.NDArray[np.int8]  # CENSORED, FILL or CANCEL
    ahead: F64  # visible shares queued ahead at arrival
    qty: F64
    side: npt.NDArray[np.uint8]


def order_lifetimes(tape: Records, t0_ns: int, t1_ns: int) -> Lifetimes:
    """Builds lifetimes for orders added at the touch in [t0, t1) from a replay tape.

    Partial cancels do not end a lifetime; the order still competes for a fill.
    A replace ends it as a cancel, because the replacement loses time priority.
    """
    typ = tape["type"]
    flags = tape["flags"]
    ts = tape["ts"].astype(np.int64)
    ids = tape["id"]
    add = (typ == ADD) & ((flags & AT_BEST) != 0) & ((flags & REGULAR) != 0) & (ts >= t0_ns) & (ts < t1_ns)
    a_idx = np.flatnonzero(add)
    known = (flags & UNKNOWN_REF) == 0
    fill = ((typ == EXECUTE) | (typ == EXECUTE_PRICE)) & known
    cancel = ((typ == DELETE) | ((typ == REPLACE) & ((flags & REPLACE_OUT) != 0))) & known
    t_idx = np.flatnonzero(fill | cancel)
    t_ids = ids[t_idx]
    # First terminal row per id (rows are in time order).
    u_ids, first = np.unique(t_ids, return_index=True)
    first_row = t_idx[first]
    a_ids = ids[a_idx]
    pos = np.searchsorted(u_ids, a_ids)
    pos_c = np.minimum(pos, len(u_ids) - 1) if len(u_ids) else np.zeros_like(pos)
    found = (len(u_ids) > 0) & (u_ids[pos_c] == a_ids) if len(u_ids) else np.zeros(len(a_ids), bool)
    end_row = np.where(found, first_row[pos_c] if len(u_ids) else 0, -1)
    found &= end_row > a_idx
    end_ts = np.where(found, ts[np.maximum(end_row, 0)], t1_ns)
    late = end_ts > t1_ns
    outcome = np.full(len(a_idx), CENSORED, dtype=np.int8)
    is_fill = found & ~late & fill[np.maximum(end_row, 0)]
    is_cancel = found & ~late & cancel[np.maximum(end_row, 0)] & ~is_fill
    outcome[is_fill] = FILL
    outcome[is_cancel] = CANCEL
    end_ts = np.minimum(end_ts, t1_ns)
    dur = (end_ts - ts[a_idx]) / 1e9
    return Lifetimes(
        duration_s=dur.astype(np.float64),
        outcome=outcome,
        ahead=tape["ahead"][a_idx].astype(np.float64),
        qty=tape["qty"][a_idx].astype(np.float64),
        side=tape["side"][a_idx],
    )


@dataclass(frozen=True)
class StepFunction:
    times: F64  # jump times, increasing
    values: F64  # value just after each jump
    start: float  # value before the first jump

    def __call__(self, t: npt.ArrayLike) -> F64:
        tt = np.asarray(t, dtype=np.float64)
        i = np.searchsorted(self.times, tt, side="right") - 1
        out: F64 = np.where(i >= 0, self.values[np.maximum(i, 0)], self.start)
        return out


def _risk_table(dur: F64, outcome: npt.NDArray[np.int8]) -> tuple[F64, F64, F64, F64]:
    """Unique event times with numbers at risk and event counts by cause."""
    order = np.argsort(dur, kind="stable")
    d, o = dur[order], outcome[order]
    times, first = np.unique(d, return_index=True)
    n = len(d)
    at_risk = (n - first).astype(np.float64)
    grp = np.searchsorted(times, d)
    fills = np.bincount(grp, weights=(o == FILL).astype(float), minlength=len(times))
    cancels = np.bincount(grp, weights=(o == CANCEL).astype(float), minlength=len(times))
    return times, at_risk, fills, cancels


def kaplan_meier_fill(lt: Lifetimes) -> StepFunction:
    """KM 'survival to fill' S(t), treating cancels and window end as censoring."""
    times, n, f, _ = _risk_table(lt.duration_s, lt.outcome)
    s = np.cumprod(1.0 - f / n)
    return StepFunction(times, s, 1.0)


@dataclass(frozen=True)
class CompetingRisks:
    fill: StepFunction  # cumulative incidence of a fill by t
    cancel: StepFunction  # cumulative incidence of a cancel by t
    survival: StepFunction  # P(still resting at t)


def aalen_johansen(lt: Lifetimes) -> CompetingRisks:
    times, n, f, c = _risk_table(lt.duration_s, lt.outcome)
    s = np.cumprod(1.0 - (f + c) / n)
    s_prev = np.concatenate([[1.0], s[:-1]])
    cif_f = np.cumsum(s_prev * f / n)
    cif_c = np.cumsum(s_prev * c / n)
    return CompetingRisks(StepFunction(times, cif_f, 0.0), StepFunction(times, cif_c, 0.0), StepFunction(times, s, 1.0))


@dataclass(frozen=True)
class StratifiedFill:
    edges: F64  # queue-ahead bin edges (shares)
    count: I64
    horizon_s: F64
    km_fill: F64  # (bins, horizons) 1 - S_KM(t)
    aj_fill: F64  # (bins, horizons) cumulative incidence of a fill
    aj_cancel: F64


def fill_by_queue_position(lt: Lifetimes, edges: npt.ArrayLike, horizons_s: npt.ArrayLike) -> StratifiedFill:
    e = np.asarray(edges, dtype=np.float64)
    h = np.asarray(horizons_s, dtype=np.float64)
    which = np.digitize(lt.ahead, e) - 1
    B = len(e) - 1
    km = np.full((B, len(h)), np.nan)
    ajf = np.full((B, len(h)), np.nan)
    ajc = np.full((B, len(h)), np.nan)
    cnt = np.zeros(B, dtype=np.int64)
    for b in range(B):
        sel = which == b
        cnt[b] = int(sel.sum())
        if cnt[b] < 20:
            continue
        sub = Lifetimes(lt.duration_s[sel], lt.outcome[sel], lt.ahead[sel], lt.qty[sel], lt.side[sel])
        km[b] = 1.0 - kaplan_meier_fill(sub)(h)
        cr = aalen_johansen(sub)
        ajf[b] = cr.fill(h)
        ajc[b] = cr.cancel(h)
    return StratifiedFill(e, cnt, h, km, ajf, ajc)
