"""Fund test: reading Yahoo chart data, costs and no look-ahead for state-gated momentum on IMTM minus EFA."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import fund  # noqa: E402

CHART = {
    "chart": {
        "result": [
            {
                "meta": {"gmtoffset": -18000},
                "timestamp": [1421245800, 1421332200, 1421418600],  # 14, 15, 16 Jan 2015, 09:30 New York
                "indicators": {"adjclose": [{"adjclose": [20.0, None, 21.0]}]},
            }
        ]
    }
}


def test_parse_chart_uses_exchange_dates_and_skips_gaps() -> None:
    d, p = fund.parse_chart(CHART)
    assert d.tolist() == [20150114, 20150116]
    assert p.tolist() == [20.0, 21.0]


def test_load_aligns_funds_on_efa_dates(tmp_path: Path) -> None:
    efa = json.loads(json.dumps(CHART))
    efa["chart"]["result"][0]["indicators"]["adjclose"][0]["adjclose"] = [10.0, 10.5, 11.0]
    (tmp_path / "EFA.json").write_text(json.dumps(efa))
    (tmp_path / "IMTM.json").write_text(json.dumps(CHART))
    dates, ret = fund.load(tmp_path)
    assert dates.tolist() == [20150114, 20150115, 20150116]
    assert ret[1, 1] == pytest.approx(0.05)
    assert np.isnan(ret[1, 0])
    assert ret[2, 0] == pytest.approx(0.05)


def _panel(seed: int = 3, months: int = 60) -> tuple[np.ndarray, np.ndarray]:
    rng = np.random.default_rng(seed)
    dates = np.array([(2010 + m // 12) * 10000 + (m % 12 + 1) * 100 + d for m in range(months) for d in range(1, 22)])
    ret = rng.normal(0.0006, 0.01, (len(dates), 2))
    return dates, ret


def test_no_look_ahead() -> None:
    dates, ret = _panel()
    base = fund.strategy(dates, ret)
    t = 1000
    later = ret.copy()
    later[t + 1 :] = 0.3
    np.testing.assert_allclose(fund.strategy(dates, later)[: t + 1], base[: t + 1], equal_nan=True)
    assert np.isfinite(base[t])


def test_gate_off_after_a_falling_market() -> None:
    dates, ret = _panel()
    ret[:, 1] = -0.002  # EFA falls every day, so the 36-month gate never opens
    out = fund.strategy(dates, ret)
    assert np.allclose(out[np.isfinite(out)], 0.0)


def test_spread_is_long_imtm_short_efa_with_costs(monkeypatch: pytest.MonkeyPatch) -> None:
    dates, ret = _panel()
    ret[:, 1] = 0.001  # a rising market keeps the gate open
    paid = fund.strategy(dates, ret)
    monkeypatch.setattr(fund, "TRADE_COST", 0.0)
    monkeypatch.setattr(fund, "BORROW_PER_YEAR", 0.0)
    free = fund.strategy(dates, ret)
    first = int(np.flatnonzero(np.isfinite(free))[0])
    gap = free[first:] - paid[first:]
    assert np.all(gap > 0)
    assert gap[0] > gap[1]  # trading cost on the first day, borrow every day
    assert np.corrcoef(free[first + 1 : first + 20], (ret[:, 0] - ret[:, 1])[first + 1 : first + 20])[0, 1] > 0.99
