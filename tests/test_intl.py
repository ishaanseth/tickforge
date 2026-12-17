"""Non-US test of rule 13: the country-file parser, the K mapping, costs and no look-ahead."""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import intl  # noqa: E402

DAT = """
     Value-Weight Dollar Returns      All 4 Data Items Not Reqd
                -- BE/ME --   --- E/P ---
          Mkt   High    Low   High    Low
197501   5.27   4.03   4.32   5.10   3.06
197502 -99.99  16.21  12.74  17.50  13.44
197503   2.13   3.48   0.48   5.90  -1.26

     Value-Weight Local  Returns      All 4 Data Items Not Reqd
          Mkt   High    Low   High    Low
197501   9.00   4.03   4.32   5.10   3.06
"""


def test_parse_reads_first_table_only() -> None:
    m, v = intl.parse_dat(DAT)
    assert m.tolist() == [197501, 197502, 197503]
    assert v[0] == pytest.approx(0.0527)
    assert np.isnan(v[1])


def test_load_aligns_countries(tmp_path: Path) -> None:
    z = tmp_path / "c.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr("Japan.Dat", DAT)
        f.writestr("UK.Dat", DAT.replace("197501", "197412", 1))
    months, names, ret = intl.load(z)
    assert names == ["Japan", "UK"]
    assert months.tolist() == [197412, 197501, 197502, 197503]
    assert np.isnan(ret[0, 0])
    assert ret[0, 1] == pytest.approx(0.0527)


@pytest.mark.parametrize(("n", "k"), [(8, 2), (13, 3), (18, 4), (20, 4), (21, 4), (49, 10)])
def test_k_scales_ten_of_49(n: int, k: int) -> None:
    assert intl.k_for(n) == k


def _panel(seed: int = 0, months: int = 90, n: int = 12) -> np.ndarray:
    rng = np.random.default_rng(seed)
    return rng.normal(0.01, 0.05, (months, n))


def test_weights_use_only_the_past() -> None:
    ret = _panel()
    j = 60
    w = intl.weights(ret, j)
    later = ret.copy()
    later[j + 1 :] = 9.0
    w2 = intl.weights(later, j)
    assert w is not None
    assert w2 is not None
    np.testing.assert_allclose(w2, w)
    assert abs(w.sum()) < 1e-12
    assert (w > 0).sum() == intl.k_for(12)


def test_weights_need_history_and_enough_countries() -> None:
    ret = _panel()
    assert intl.weights(ret, intl.HISTORY - 1) is None
    ret[:, 5:] = np.nan
    assert intl.weights(ret, 60) is None


def test_backtest_charges_costs() -> None:
    months = np.arange(len(_panel()), dtype=np.int64) + 197501
    _, free = intl.backtest(months, _panel(), 0.0, 0.0)
    _, paid = intl.backtest(months, _panel(), 0.001, 0.0025)
    assert len(free) == len(paid) > 0
    assert np.all(paid <= free + 1e-15)
    assert (free - paid)[0] > 0
