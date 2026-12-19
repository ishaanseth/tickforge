"""Round 94: timing the Nifty with the world's news about India."""

from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r94  # noqa: E402


def _row(a1: str, a2: str, quad: str, n: str, tone: str) -> str:
    f = [""] * 58
    f[r94.A1], f[r94.A2], f[r94.QUAD], f[r94.ARTICLES], f[r94.TONE] = a1, a2, quad, n, tone
    return "\t".join(f)


def test_aggregate_keeps_indian_actors_and_weights_tone_by_articles() -> None:
    text = "\n".join([_row("IND", "", "1", "4", "2.0"), _row("USA", "IND", "4", "6", "-3.0"),
                      _row("USA", "CHN", "4", "9", "-9.0")])  # fmt: skip
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("x.CSV", text)
    a = r94.aggregate(buf.getvalue())
    assert a == {"events": 2.0, "articles": 10.0, "tone_x_articles": 8.0 - 18.0, "conflict_articles": 6.0}
    assert r94.N_TESTS94 == 179


def test_high_conflict_is_sold() -> None:
    x = np.r_[np.zeros(250), [0.5]]
    assert r94.signal(x, -1.0)[250] == -1.0
