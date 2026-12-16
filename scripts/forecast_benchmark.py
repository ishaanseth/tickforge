"""Out-of-sample mid-price direction forecasting on real Nasdaq ITCH days.

    python scripts/forecast_benchmark.py                     # tabular models (needs scikit-learn)
    python scripts/forecast_benchmark.py --deep              # also a DeepLOB-style CNN-LSTM (needs torch)

Train on --train day, test on --test day, per symbol. The label is the sign of
the mid change over the next --horizon grid steps (down / flat / up). Results go
to results/real/forecast.json; nothing is typed in by hand.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import numpy.typing as npt

import tickforge as tf
from tickforge import forecast as fcst
from tickforge import microstructure as mstr
from tickforge._dtypes import OPEN_NS

S = 10**9


def metrics(y: npt.NDArray[np.int64], proba: npt.NDArray[np.float64]) -> dict[str, float]:
    from sklearn.metrics import accuracy_score, f1_score, log_loss

    p = np.clip(proba, 1e-9, 1.0)
    p = p / p.sum(axis=1, keepdims=True)
    pred = p.argmax(axis=1)
    return {
        "accuracy": float(accuracy_score(y, pred)),
        "macro_f1": float(f1_score(y, pred, average="macro", labels=[0, 1, 2], zero_division=0)),
        "log_loss": float(log_loss(y, p, labels=[0, 1, 2])),
    }


def tabular(tr: fcst.Dataset, te: fcst.Dataset, seed: int) -> dict[str, dict[str, float]]:
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.neural_network import MLPClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    out: dict[str, dict[str, float]] = {}
    prior = np.bincount(tr.y, minlength=3) / len(tr.y)
    out["class prior"] = metrics(te.y, np.tile(prior, (len(te.y), 1)))
    models: list[tuple[str, Any, list[str] | None]] = [
        ("logistic, L1 imbalance", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)), ["imb_1"]),
        ("logistic, all features", make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=0.1)), None),
        (
            "gradient boosting",
            HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, early_stopping=True, random_state=seed),
            None,
        ),
        (
            "MLP (64-64)",
            make_pipeline(
                StandardScaler(),
                MLPClassifier((64, 64), alpha=1e-3, early_stopping=True, max_iter=200, random_state=seed),
            ),
            None,
        ),
    ]
    for name, model, cols in models:
        Xtr = tr.subset(cols) if cols else tr.X
        Xte = te.subset(cols) if cols else te.X
        t = time.perf_counter()
        model.fit(Xtr, tr.y)
        fit_s = time.perf_counter() - t
        res = metrics(te.y, model.predict_proba(Xte))
        res["fit_seconds"] = fit_s
        out[name] = res
    return out


def deeplob(
    g_tr: mstr.GridBook, g_te: mstr.GridBook, tr: fcst.Dataset, te: fcst.Dataset, window: int, epochs: int, seed: int
) -> dict[str, float]:
    """A compact DeepLOB-style model (Zhang, Zohren & Roberts 2019): conv blocks over
    (price, size) pairs and levels, an inception module, then an LSTM."""
    import torch
    from torch import nn

    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    Xtr_raw = fcst.lob_tensor(g_tr)
    Xte_raw = fcst.lob_tensor(g_te)
    mu, sd = Xtr_raw.mean(0), Xtr_raw.std(0) + 1e-6
    Xtr_raw = ((Xtr_raw - mu) / sd).astype(np.float32)
    Xte_raw = ((Xte_raw - mu) / sd).astype(np.float32)

    def rows_with_window(ds: fcst.Dataset) -> tuple[npt.NDArray[np.int64], npt.NDArray[np.int64]]:
        ok = ds.rows >= window - 1
        return ds.rows[ok], ds.y[ok]

    r_tr, y_tr = rows_with_window(tr)
    r_te, y_te = rows_with_window(te)
    xtr, xte = torch.from_numpy(Xtr_raw), torch.from_numpy(Xte_raw)
    offs = torch.arange(-window + 1, 1)

    def batch(x: torch.Tensor, rows: npt.NDArray[np.int64]) -> torch.Tensor:
        idx = torch.from_numpy(rows)[:, None] + offs[None, :]
        return x[idx].unsqueeze(1)  # (B, 1, window, 40)

    class Net(nn.Module):  # type: ignore[misc,unused-ignore]  # nn is Any where torch is absent (CI)
        def __init__(self) -> None:
            super().__init__()
            act = nn.LeakyReLU(0.01)
            c = 16
            self.conv = nn.Sequential(
                nn.Conv2d(1, c, (1, 2), stride=(1, 2)), act, nn.Conv2d(c, c, (4, 1), padding="same"), act,
                nn.Conv2d(c, c, (1, 2), stride=(1, 2)), act, nn.Conv2d(c, c, (4, 1), padding="same"), act,
                nn.Conv2d(c, c, (1, 10)), act, nn.Conv2d(c, c, (4, 1), padding="same"), act,
            )  # fmt: skip
            self.inc = nn.ModuleList(
                [
                    nn.Sequential(nn.Conv2d(c, 32, 1), act, nn.Conv2d(32, 32, (3, 1), padding="same"), act),
                    nn.Sequential(nn.Conv2d(c, 32, 1), act, nn.Conv2d(32, 32, (5, 1), padding="same"), act),
                    nn.Sequential(nn.MaxPool2d((3, 1), stride=1, padding=(1, 0)), nn.Conv2d(c, 32, 1), act),
                ]
            )
            self.lstm = nn.LSTM(96, 64, batch_first=True)
            self.head = nn.Linear(64, 3)

        def forward(self, x: torch.Tensor) -> torch.Tensor:
            h = self.conv(x)
            h = torch.cat([m(h) for m in self.inc], dim=1)  # (B, 96, T, 1)
            h = h.squeeze(-1).transpose(1, 2)
            o, _ = self.lstm(h)
            out: torch.Tensor = self.head(o[:, -1])
            return out

    net = Net()
    opt = torch.optim.Adam(net.parameters(), lr=1e-3)
    loss_fn = nn.CrossEntropyLoss()
    # Hold out the last 10% of the training day for early stopping.
    cut = int(len(r_tr) * 0.9)
    fit_r, fit_y, val_r, val_y = r_tr[:cut], y_tr[:cut], r_tr[cut:], y_tr[cut:]

    def predict(x: torch.Tensor, rows: npt.NDArray[np.int64]) -> npt.NDArray[np.float64]:
        net.eval()
        out = []
        with torch.no_grad():
            for i in range(0, len(rows), 1024):
                out.append(torch.softmax(net(batch(x, rows[i : i + 1024])), 1).numpy())
        return np.concatenate(out).astype(np.float64)

    best, best_state, t = np.inf, None, time.perf_counter()
    for _ in range(epochs):
        net.train()
        perm = rng.permutation(len(fit_r))
        for i in range(0, len(perm), 256):
            j = perm[i : i + 256]
            opt.zero_grad()
            loss = loss_fn(net(batch(xtr, fit_r[j])), torch.from_numpy(fit_y[j]))
            loss.backward()
            opt.step()
        vl = metrics(val_y, predict(xtr, val_r))["log_loss"]
        if vl < best:
            best, best_state = vl, {k: v.clone() for k, v in net.state_dict().items()}
    if best_state is not None:
        net.load_state_dict(best_state)
    res = metrics(y_te, predict(xte, r_te))
    res["fit_seconds"] = time.perf_counter() - t
    res["parameters"] = float(sum(p.numel() for p in net.parameters()))
    return res


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbols", nargs="+", default=["AAPL", "MSFT", "INTC", "CSCO"])
    ap.add_argument("--train", default="07302019")
    ap.add_argument("--test", default="08302019")
    ap.add_argument("--data-dir", type=Path, default=Path("data"))
    ap.add_argument("--step-ms", type=int, default=250)
    ap.add_argument("--horizon", type=int, default=20, help="grid steps ahead")
    ap.add_argument("--deep", action="store_true")
    ap.add_argument("--window", type=int, default=100)
    ap.add_argument("--epochs", type=int, default=6)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", type=Path, default=Path("results/real/forecast.json"))
    a = ap.parse_args()
    t0, t1 = OPEN_NS + 30 * 60 * S, OPEN_NS + 360 * 60 * S
    step = a.step_ms * 1_000_000
    report: dict[str, Any] = {
        "train": a.train,
        "test": a.test,
        "window": "10:00-15:30",
        "step_ms": a.step_ms,
        "horizon_steps": a.horizon,
        "label": "sign of mid[t+h] - mid[t]: down / flat / up",
        "symbols": {},
    }
    for sym in a.symbols:
        g_tr = mstr.grid_book(tf.read_events(a.data_dir / f"{a.train}_{sym}.tfev"), t0, t1, step, 10)
        g_te = mstr.grid_book(tf.read_events(a.data_dir / f"{a.test}_{sym}.tfev"), t0, t1, step, 10)
        tr, te = fcst.make_dataset(g_tr, a.horizon), fcst.make_dataset(g_te, a.horizon)
        res: dict[str, Any] = {
            "n_train": len(tr.y),
            "n_test": len(te.y),
            "test_class_shares": (np.bincount(te.y, minlength=3) / len(te.y)).tolist(),
            "models": tabular(tr, te, a.seed),
        }
        if a.deep:
            res["models"]["DeepLOB-style CNN-LSTM"] = deeplob(g_tr, g_te, tr, te, a.window, a.epochs, a.seed)
        report["symbols"][sym] = res
        print(sym, json.dumps(res, indent=1))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(report, indent=2))
    print("wrote", a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
