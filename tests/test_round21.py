"""Round 21: the moon's age and the moon rule's positions."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "round3"))

import r21  # noqa: E402


@pytest.mark.parametrize(
    ("day", "phase"),
    [
        (20170821, 0.0),  # total solar eclipse, a new moon, 18:30 UTC
        (20240408, 0.0),  # total solar eclipse, a new moon, 18:21 UTC
        (20180131, 0.5),  # total lunar eclipse, a full moon, 13:27 UTC
        (20250314, 0.5),  # total lunar eclipse, a full moon, 06:55 UTC
    ],
)
def test_mean_moon_is_within_a_day_of_known_eclipses(day: int, phase: float) -> None:
    age = float(r21.moon_age(np.array([day]))[0])
    target = phase * r21.SYNODIC
    gap = min(abs(age - target), r21.SYNODIC - abs(age - target))
    assert gap < 1.0


def test_positions_by_mode() -> None:
    days = np.array([20240408, 20240411, 20240415, 20240423])  # ages about 29.2, 2.6, 6.6 and 14.6 days
    age = r21.moon_age(days)
    assert age[1] < 3.5 < age[2]
    assert 14 < age[3] < 16
    assert r21.moon_position(days, 3, "long_flat").tolist() == [1.0, 1.0, 0.0, 0.0]
    assert r21.moon_position(days, 7, "long_short").tolist() == [1.0, 1.0, 1.0, -1.0]
    assert r21.moon_position(days, 3, "long_short").tolist() == [1.0, 1.0, 0.0, -1.0]


def test_bar_and_grid() -> None:
    assert pytest.approx(0.05 / 85) == r21.ALPHA21
    assert len(r21.IDEA21.grid) == 4
