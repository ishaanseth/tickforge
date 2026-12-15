"""Runs every benchmark and writes results/benchmarks.json and results/benchmarks.md.

Nothing here is hand-edited: the README tables are copied from the .md this
script writes.
"""

from __future__ import annotations

import argparse
import json
import platform
import subprocess
import time
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt

import tickforge as tf
from tickforge import _core, hawkes

F64 = npt.NDArray[np.float64]


def cpu_model() -> str:
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def numpy_loglik(p: tf.FlowParams, t: F64, m: npt.NDArray[np.int32], T: float) -> float:
    """Reference exponential-Hawkes log-likelihood written with NumPy only.

    Same O(N D^2) recursion as the C++ code (shared beta), vectorised over the
    D x D state but with a Python loop over events, which is how such code is
    usually written before it is moved to a compiled language."""
    D = p.dim
    beta = float(p.beta[0, 0])
    S = np.zeros(D)  # S_j(t) = sum_{t_k^j < t} exp(-beta (t - t_k^j))
    last = 0.0
    ll = 0.0
    for tk, mk in zip(t, m, strict=True):
        S *= np.exp(-beta * (tk - last))
        last = tk
        ll += np.log(p.mu[mk] + p.alpha[mk] @ S)
        S[mk] += 1.0
    comp = p.mu.sum() * T
    counts = np.bincount(m, minlength=D).astype(float)
    tail = np.zeros(D)
    for j in range(D):
        tail[j] = np.sum(np.exp(-beta * (T - t[m == j])))
    comp += float(np.sum(p.alpha.sum(axis=0) / beta * (counts - tail)))
    return float(ll - comp)


def timeit(fn: Any, repeat: int = 5) -> float:
    best = float("inf")
    for _ in range(repeat):
        t0 = time.perf_counter()
        fn()
        best = min(best, time.perf_counter() - t0)
    return best


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", type=Path, default=Path("build"))
    ap.add_argument("--out", type=Path, default=Path("results"))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    out: dict[str, Any] = {
        "machine": {
            "cpu": cpu_model(),
            "cores": __import__("os").cpu_count(),
            "python": platform.python_version(),
            "numpy": np.__version__,
            "platform": platform.platform(),
        }
    }
    try:
        cxx = subprocess.run(["c++", "--version"], capture_output=True, text=True, check=False).stdout
        out["machine"]["compiler"] = cxx.splitlines()[0] if cxx else "unknown"
    except OSError:
        out["machine"]["compiler"] = "unknown"

    # 1. Google Benchmark micro-benchmarks.
    gb = subprocess.run(
        [
            str(a.build / "tf_bench"),
            "--benchmark_format=json",
            "--benchmark_min_time=1s",
            "--benchmark_repetitions=3",
            "--benchmark_report_aggregates_only=true",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    rows = [b for b in json.loads(gb.stdout)["benchmarks"] if b.get("aggregate_name") == "median"]
    out["cpp"] = [
        {
            "name": b["run_name"],
            "time_per_iter_ns": b["real_time"] * {"ns": 1, "us": 1e3, "ms": 1e6}[b["time_unit"]],
            "items_per_second": b.get("items_per_second"),
            "bytes_per_second": b.get("bytes_per_second"),
        }
        for b in rows
    ]

    # 2. Per-message replay latency (synthetic stream; real files if present).
    lat = [json.loads(subprocess.run([str(a.build / "tf_latency")], capture_output=True, text=True, check=True).stdout)]
    for f in sorted(Path("data").glob("*_*.tfev")):
        r = subprocess.run([str(a.build / "tf_latency"), str(f)], capture_output=True, text=True, check=True)
        lat.append(json.loads(r.stdout))
    out["latency"] = lat

    # 3. Python-facing comparisons.
    p = tf.default_flow()
    t, m = hawkes.simulate(p, 120.0, seed=3)
    args = (p.mu, p.alpha.ravel(), p.beta.ravel(), t, m, 120.0)
    t_cpp = timeit(lambda: _core.hawkes_loglik(*args, grad=False))
    t_np = timeit(lambda: numpy_loglik(p, t, m, 120.0), repeat=2)
    ll_cpp = _core.hawkes_loglik(*args, grad=False)[0]
    ll_np = numpy_loglik(p, t, m, 120.0)
    out["hawkes_loglik_vs_numpy"] = {
        "events": len(t),
        "cpp_s": t_cpp,
        "numpy_s": t_np,
        "speedup": t_np / t_cpp,
        "abs_diff": abs(ll_cpp - ll_np),
    }

    eng = _core.MatchingEngine(1 << 20)
    n_calls = 200_000

    def calls() -> None:
        for i in range(n_calls):
            eng.submit_limit(i + 1, i & 1, 1_000_000 + (100 if i & 1 else -100) * (1 + i % 20), 100)

    t_calls = timeit(calls, repeat=1)
    out["pybind11_submit_limit"] = {"calls": n_calls, "ns_per_call": t_calls / n_calls * 1e9}

    ev = tf.SyntheticMarket(horizon_s=1800.0, seed=42).generate()
    t_rep = timeit(lambda: tf.replay(ev, tape=True))
    out["python_replay_with_tape"] = {"events": len(ev), "seconds": t_rep, "events_per_second": len(ev) / t_rep}

    (a.out / "benchmarks.json").write_text(json.dumps(out, indent=2))

    md = [
        f"Machine: {out['machine']['cpu']}, {out['machine']['cores']} cores, {out['machine']['compiler']}, "
        f"Python {out['machine']['python']}. Medians of 3 repetitions.",
        "",
        "| Benchmark | Time / iteration | Throughput |",
        "|---|---:|---:|",
    ]
    for b in out["cpp"]:
        tp = f"{b['items_per_second'] / 1e6:.2f} M items/s" if b["items_per_second"] else ""
        if b["bytes_per_second"]:
            tp += f", {b['bytes_per_second'] / 2**30:.2f} GiB/s"
        t_ns = b["time_per_iter_ns"]
        ts = f"{t_ns:.0f} ns" if t_ns < 1e4 else f"{t_ns / 1e6:.2f} ms"
        md.append(f"| `{b['name']}` | {ts} | {tp} |")
    md += [
        "",
        "| Replay latency per message (tape on) | p50 | p90 | p99 | p99.9 | max |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for x in lat:
        md.append(
            f"| {Path(x['source']).name} ({x['messages']:,} msgs) | {x['p50_ns']} ns | {x['p90_ns']} ns | "
            f"{x['p99_ns']} ns | {x['p999_ns']} ns | {x['max_ns'] / 1e3:.1f} us |"
        )
    h = out["hawkes_loglik_vs_numpy"]
    pb = out["pybind11_submit_limit"]
    pr = out["python_replay_with_tape"]
    md += [
        "",
        f"- 6-d Hawkes log-likelihood on {h['events']:,} events: C++ {h['cpp_s'] * 1e3:.2f} ms vs NumPy "
        f"{h['numpy_s'] * 1e3:.0f} ms ({h['speedup']:.0f}x), |difference| = {h['abs_diff']:.1e}.",
        f"- `MatchingEngine.submit_limit` called from Python: {pb['ns_per_call']:.0f} ns per call "
        "(includes building the fills list).",
        f"- `tickforge.replay` from Python with the full tape: {pr['events_per_second'] / 1e6:.1f} M events/s.",
    ]
    (a.out / "benchmarks.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
